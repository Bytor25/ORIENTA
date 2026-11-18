"""V-07 y V-08: transiciones de estado por acción del administrador."""

import pytest

from app.core.exceptions import ResourceConflictError
from app.ingestion.models import StationState as S
from app.stations import state_machine as sm

LISTENING = [S.NO_DATA, S.ACTIVE, S.WARNING, S.ERROR]


@pytest.mark.parametrize("state", LISTENING)
def test_disable_without_hiding_goes_to_inactive(state):
    assert sm.after_disable(state, hide=False) is S.INACTIVE


@pytest.mark.parametrize("state", LISTENING)
def test_disable_hiding_goes_to_hidden(state):
    assert sm.after_disable(state, hide=True) is S.HIDDEN


@pytest.mark.parametrize("state", [S.INACTIVE, S.HIDDEN, S.DELETED])
def test_disable_is_not_allowed_from_other_states(state):
    with pytest.raises(ResourceConflictError):
        sm.after_disable(state, hide=False)


def test_enable_goes_to_no_data_until_the_first_message():
    assert sm.after_enable(S.INACTIVE) is S.NO_DATA


def test_a_hidden_station_cannot_be_enabled_directly():
    with pytest.raises(ResourceConflictError) as error:
        sm.after_enable(S.HIDDEN)
    assert "mostrarse" in error.value.message


@pytest.mark.parametrize("state", LISTENING + [S.DELETED])
def test_enable_is_only_for_inactive(state):
    with pytest.raises(ResourceConflictError):
        sm.after_enable(state)


def test_show_goes_from_hidden_to_inactive_without_enabling():
    assert sm.after_show(S.HIDDEN) is S.INACTIVE


@pytest.mark.parametrize("state", LISTENING + [S.INACTIVE, S.DELETED])
def test_show_is_only_for_hidden(state):
    with pytest.raises(ResourceConflictError):
        sm.after_show(state)


@pytest.mark.parametrize("state", LISTENING + [S.INACTIVE, S.HIDDEN])
def test_delete_is_allowed_from_every_state_but_deleted(state):
    assert sm.after_delete(state) is S.DELETED


def test_deleted_is_final():
    with pytest.raises(ResourceConflictError):
        sm.after_delete(S.DELETED)


def test_button_label_follows_the_state():
    """RF-64."""
    assert all(sm.button_label(s) == "Deshabilitar" for s in LISTENING)
    assert sm.button_label(S.INACTIVE) == "Habilitar"
    assert sm.button_label(S.HIDDEN) == "Mostrar"
    assert sm.button_label(S.DELETED) is None


def test_visibility_rules():
    """Especificación §2.2."""
    for state in LISTENING + [S.INACTIVE]:
        assert sm.visible_on_public_map(state)
        assert sm.visible_to_admin_list(state)
    assert not sm.visible_on_public_map(S.HIDDEN)
    assert sm.visible_to_admin_list(S.HIDDEN)  # el administrador la ve en el listado
    assert not sm.visible_on_public_map(S.DELETED)
    assert not sm.visible_to_admin_list(S.DELETED)


def test_hiding_an_inactive_station_is_not_offered_pa_37():
    """PA-37 abierto: V-07 solo ofrece Habilitar en una estación Inactive."""
    with pytest.raises(ResourceConflictError):
        sm.after_disable(S.INACTIVE, hide=True)
