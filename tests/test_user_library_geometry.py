# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez, IngeTrazo contributors and Pair Programmer.
#"Editar geometria": salvar a malha editada na cena de volta na biblioteca."""
from __future__ import annotations

import pytest

from core import user_library
from core.group import Group
from core.scene import Scene
from trazomob.integrations import library_links
from views import component_loader


@pytest.fixture
def library(tmp_path, monkeypatch):
    root = tmp_path / "biblioteca"
    monkeypatch.setenv("INGETRAZO_COMPONENTS", str(root))
    return root


def _obj(path, faces: int) -> None:
    lines = ["v 0 0 0", "v 1 0 0", "v 1 1 0", "v 0 1 0"]
    if faces == 1:
        lines.append("f 1 2 3 4")
    else:
        lines.extend(["v 0 0 1", "f 1 2 3", "f 1 4 5"])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_replace_geometry_keeps_id_and_updates_definition(library, tmp_path):
    original = tmp_path / "original.obj"
    _obj(original, 1)
    entry = user_library.register(original, nombre="Peça")

    edited = tmp_path / "editada.obj"
    _obj(edited, 2)
    group = component_loader.load_group(edited)

    updated = user_library.replace_geometry(entry["id"], group)
    assert updated is not None
    assert updated["id"] == entry["id"]
    assert updated["nombre"] == "Peça"
    assert updated["modo"] == "gerenciado"
    assert updated["archivo"] == f"models/{entry['id']}/{entry['id']}.igz"

    path = user_library.resolve(updated)
    assert path is not None and path.is_file()
    loaded = component_loader.load_component(updated, strict=True)
    assert loaded is not None
    assert len(loaded.group.mesh.faces) == 2
    assert user_library.thumbnail(updated) is not None


def test_replace_geometry_rejects_empty_group(library, tmp_path):
    source = tmp_path / "original.obj"
    _obj(source, 1)
    entry = user_library.register(source, nombre="Peça")

    with pytest.raises(ValueError, match="não tem geometria"):
        user_library.replace_geometry(entry["id"], Group(name="Vazia"))


def test_replace_geometry_rejects_placeholder_frame(library, tmp_path):
    source = tmp_path / "original.obj"
    _obj(source, 1)
    entry = user_library.register(source, nombre="Peça")

    stub = Group(name="Stub")
    stub.mesh = library_links._placeholder_mesh({
        "library": "user",
        "id": entry["id"],
        "entry": {"cm": [100.0, 50.0, 80.0]},
    })

    with pytest.raises(ValueError, match="vínculo ausente"):
        user_library.replace_geometry(entry["id"], stub)


def test_refresh_user_groups_updates_every_instance(library, tmp_path):
    source = tmp_path / "original.obj"
    _obj(source, 1)
    entry = user_library.register(source, nombre="Peça")

    edited = tmp_path / "editada.obj"
    _obj(edited, 2)
    group = component_loader.load_group(edited)
    updated = user_library.replace_geometry(entry["id"], group)
    assert updated is not None

    scene = Scene()
    for _ in range(2):
        instance = Group(name="Peça")
        instance.mesh = component_loader.load_group(source).mesh
        library_links.set_link(
            instance, library_links.link_from_entry(entry, library="user"))
        scene.groups.append(instance)

    count = library_links.refresh_user_groups(scene, entry["id"], updated)
    assert count == 2
    for instance in scene.groups:
        assert len(instance.mesh.faces) == 2
        assert library_links.link_of(instance)["rev"] == \
            library_links.link_from_entry(updated, library="user")["rev"]


def test_replace_geometry_and_scene_editor_preserve_pbr_materials(
    library, tmp_path
):
    """Editar PBR na cena + Save geometry grava PBR na ficha, no .igz e na próxima inserção."""
    import os
    from PySide6.QtWidgets import QApplication
    from trazomob.ui.material_editor_dialog import MaterialEditorDialog

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    assert app is not None

    source = tmp_path / "sofa.obj"
    source.write_text(
        "v 0 0 0\nv 2 0 0\nv 2 1 0\nv 0 1 0\nf 1 2 3 4\n",
        encoding="utf-8",
    )
    entry = user_library.register(source, nombre="Sofá")
    loaded = component_loader.load_component(entry, strict=True)
    placed = loaded.group
    placed.mesh.faces[0].attrs = {"mat": "Tecido_Sofa", "color": (0.6, 0.5, 0.4)}
    library_links.mark_built_component(placed, entry, library="user")

    scene = Scene()
    scene.groups.append(placed)

    dlg = MaterialEditorDialog(scene)
    try:
        idx_tecido = dlg.cb_type.findData("tecido")
        assert dlg.select_material_by_name("Tecido_Sofa") is True
        dlg.cb_type.setCurrentIndex(idx_tecido)
        dlg._save_and_close()
    finally:
        dlg.close()

    assert placed.ext["trazomob_render_materials"]["Tecido_Sofa"]["type"] == "tecido"

    updated = user_library.replace_geometry(entry["id"], placed)
    assert updated is not None
    assert updated["render_materials"]["Tecido_Sofa"]["type"] == "tecido"
    assert user_library.get(entry["id"])["render_materials"]["Tecido_Sofa"]["type"] == "tecido"

    # Reabrindo o componente em uma nova cena (ou sem depender do cache), o PBR já vem pronto
    reloaded = component_loader.load_component(user_library.get(entry["id"]), strict=True)
    assert reloaded is not None
    assert reloaded.group.ext["trazomob_render_materials"]["Tecido_Sofa"]["type"] == "tecido"
    assert "igz_link" not in reloaded.group.ext

    # Instâncias existentes na cena também recebem o PBR atualizado no refresh
    count = library_links.refresh_user_groups(scene, entry["id"], updated)
    assert count == 1
    assert placed.ext["trazomob_render_materials"]["Tecido_Sofa"]["type"] == "tecido"


def test_component_thumbnail_dense_mesh_is_solid_and_preserves_deferred_mesh(tmp_path, monkeypatch):
    """Miniatura de malha densa não pode ficar furada (efeito raio-X) e preserva DeferredMesh."""
    from PySide6.QtGui import QImage, QVector3D
    from PySide6.QtWidgets import QApplication
    from core import _native
    from core.group import Group
    from core.mesh import DeferredMesh, Mesh
    from core.scene import Scene
    from formats import igz
    from views import component_thumbs

    QApplication.instance() or QApplication([])
    monkeypatch.setattr(_native, "wanted", lambda: True)

    tex_path = tmp_path / "tecido_azul.png"
    tex_img = QImage(16, 16, QImage.Format_RGB32)
    tex_img.fill(0xFF2050A0)
    assert tex_img.save(str(tex_path), "PNG")

    # Cria caixa densamente subdividida (> 4000 faces) como um estofado detalhado
    mesh = Mesh()
    n = 34  # 6 * 34 * 34 = 6936 faces
    step = 1.0 / n
    mat_attrs = {"texture": {"path": str(tex_path), "sw": 1.0, "sh": 1.0}}

    for face_defs in (
        lambda u, v, d: [QVector3D(1.0, u, v), QVector3D(1.0, u + d, v), QVector3D(1.0, u + d, v + d), QVector3D(1.0, u, v + d)],
        lambda u, v, d: [QVector3D(0.0, u, v), QVector3D(0.0, u, v + d), QVector3D(0.0, u + d, v + d), QVector3D(0.0, u + d, v)],
        lambda u, v, d: [QVector3D(u, 0.0, v), QVector3D(u + d, 0.0, v), QVector3D(u + d, 0.0, v + d), QVector3D(u, 0.0, v + d)],
        lambda u, v, d: [QVector3D(u, 1.0, v), QVector3D(u, 1.0, v + d), QVector3D(u + d, 1.0, v + d), QVector3D(u + d, 1.0, v)],
        lambda u, v, d: [QVector3D(u, v, 1.0), QVector3D(u + d, v, 1.0), QVector3D(u + d, v + d, 1.0), QVector3D(u, v + d, 1.0)],
        lambda u, v, d: [QVector3D(u, v, 0.0), QVector3D(u, v + d, 0.0), QVector3D(u + d, v + d, 0.0), QVector3D(u + d, v, 0.0)],
    ):
        for iu in range(n):
            for iv in range(n):
                f = mesh.add_face(face_defs(iu * step, iv * step, step))
                f.attrs = dict(mat_attrs)

    scene = Scene()
    scene.groups.append(Group(mesh, name="Pufe Denso"))
    igz_path = tmp_path / "pufe.igz"
    igz.save_scene(scene, igz_path, binary=True)

    loaded = Scene()
    igz.load_into(loaded, igz_path)
    grp = loaded.groups[0]
    assert type(grp.mesh) is DeferredMesh

    component_thumbs._cache.clear()
    component_thumbs._tex_rgb_cache.clear()
    pm = component_thumbs.thumbnail(grp, size=128)
    assert type(grp.mesh) is DeferredMesh

    img = pm.toImage()
    # Centro da projeção do cubo 1x1x1 precisa estar sólido e azulado (cor real da textura)
    center_px = img.pixelColor(64, 64)
    assert center_px.alpha() >= 250
    assert center_px.blue() > center_px.red()

    holes_inside = sum(
        1 for y in range(52, 76) for x in range(52, 76)
        if img.pixelColor(x, y).alpha() < 240
    )
    assert holes_inside == 0


def test_lazy_geometry_checks_leave_deferred_mesh_unbuilt(tmp_path,
                                                          monkeypatch):
    """Perguntar «é placeholder?» ou «tem geometria?» não pode custar o weld
    de uma malha adiada na thread que abriu o documento."""
    from PySide6.QtGui import QVector3D
    from PySide6.QtWidgets import QApplication
    from core import _native
    from core.group import Group
    from core.mesh import DeferredMesh, Mesh
    from formats import igz

    QApplication.instance() or QApplication([])
    monkeypatch.setattr(_native, "wanted", lambda: True)
    # Este teste exerce o caminho Python: sem motor, o worker precisa
    # construir a malha para o primeiro paint não pagar o weld na UI.
    monkeypatch.setattr(_native, "native", None)

    mesh = Mesh()
    mesh.add_face([
        QVector3D(0, 0, 0), QVector3D(1, 0, 0),
        QVector3D(1, 1, 0), QVector3D(0, 1, 0),
    ])
    scene = Scene()
    scene.groups.append(Group(mesh, name="Caixa"))
    path = tmp_path / "caixa.igz"
    igz.save_scene(scene, path, binary=True)

    opened = Scene()
    igz.load_into(opened, path)
    group = opened.groups[0]
    assert type(group.mesh) is DeferredMesh
    assert library_links.is_placeholder_mesh(group.mesh) is False
    assert type(group.mesh) is DeferredMesh
    assert library_links._has_geometry(group) is True
    assert type(group.mesh) is DeferredMesh

    # No worker, a definição é construída por completo: o primeiro paint não
    # paga o weld de uma malha recém-lida.
    class _Proto:
        mesh = group.mesh
        children = ()

    monkeypatch.setattr(library_links, "_definition", lambda _link: _Proto)
    loaded = library_links.load_pending([(group, {"library": "user"})])
    assert loaded[0][2] is _Proto
    assert type(group.mesh) is not DeferredMesh


def test_link_rebuild_can_be_deferred_to_a_worker(library, tmp_path):
    """O host abre sem ler a biblioteca; a leição acontece no worker e a
    aplicação, na UI. O chamador direto de ``load_into`` mantém o antigo
    comportamento (vínculos prontos ao voltar)."""
    from formats import igz

    source = tmp_path / "sofa.obj"
    _obj(source, 1)
    entry = user_library.register(source, nombre="Sofá")
    proto = component_loader.load_component(entry, strict=True).group
    library_links.mark_built_component(proto, entry, library="user")

    scene = Scene()
    scene.groups.append(proto)
    path = tmp_path / "cena.igz"
    igz.save_scene(scene, path, binary=True)

    library_links._DEF_CACHE.clear()
    opened = Scene()
    igz.load_into(opened, path, rebuild_links=False)
    group = opened.groups[0]
    assert library_links.is_linked(group)
    pending = library_links.collect_pending(opened)
    assert len(pending) == 1 and pending[0][0] is group

    loaded = library_links.load_pending(pending)
    assert len(loaded) == 1 and loaded[0][2] is not None
    stats = library_links.apply_loaded(opened, loaded)
    assert stats["rebuilt"] == 1
    assert len(group.mesh.faces) == 1
    assert library_links.collect_pending(opened) == []

    # Sem o sinalizador, um leitor direto continua encontrando a geometria.
    library_links._DEF_CACHE.clear()
    plain = Scene()
    igz.load_into(plain, path)
    assert len(plain.groups[0].mesh.faces) == 1


def test_load_pending_publishes_each_ready_link(monkeypatch):
    """O aviso por vínculo permite à UI devolver cada item logo que pronto."""
    from core.mesh import Mesh

    class _Proto:
        mesh = Mesh()
        children = ()

    proto = _Proto()
    monkeypatch.setattr(library_links, "_definition", lambda _link: proto)
    targets = [(object(), {"library": "user", "id": "a"}),
               (object(), {"library": "user", "id": "b"})]
    ready = []
    loaded = library_links.load_pending(
        targets, on_one=lambda *item: ready.append(item))

    assert [item[1]["id"] for item in ready] == ["a", "b"]
    assert loaded == ready
    assert all(item[2] is proto for item in ready)


def test_late_link_rebuild_rekeys_placements():
    """Trocar a malha do marcador sem mudar ``content_version`` não pode
    deixar a época dos placements presa na cena vazia que abriu o projeto."""
    from PySide6.QtWidgets import QApplication
    from core.group import Group
    from core.mesh import Mesh
    from core.scene import Scene
    from views.viewport import Viewport

    QApplication.instance() or QApplication([])
    vp = Viewport()
    scene = Scene()
    vp.scene = scene
    group = Group(Mesh(), name="Vinculo")
    scene.groups.append(group)

    before = vp._placements_epoch()
    vp._placements_memo = ("stale", list(scene.groups))
    vp._group_chunks = {id(group): {"mesh": group.mesh}}

    # ``apply_loaded`` troca a malha do marcador; ``bump_view`` é só de vista.
    group.mesh = Mesh()
    scene.bump_view()
    vp.forget_linked_placements([group])

    assert vp._epoch_memo is None
    assert vp._epoch_same is None
    assert vp._placements_memo is None
    assert id(group) not in vp._group_chunks
    assert vp._placements_epoch() != before
