import pytest

from custom_components.solark.solark_register_map import SolArkRegisterMap


@pytest.mark.asyncio
async def test_register_map_instances_are_independent() -> None:
    """Verify register values are independent between map instances."""
    register_map_1 = SolArkRegisterMap()
    register_map_2 = SolArkRegisterMap()

    entry = SolArkRegisterMap.PV1_P

    register_map_1.set_register_value(entry, 100)
    register_map_2.set_register_value(entry, 200)

    assert register_map_1.get_register_value(entry) == 100
    assert register_map_2.get_register_value(entry) == 200

    register_map_1.set_register_value(entry, 300)

    assert register_map_1.get_register_value(entry) == 300
    assert register_map_2.get_register_value(entry) == 200
