from unittest.mock import Mock

import pytest

from custom_components.solark.map.register_map_values import RegisterMapValues
from custom_components.solark.maps.solark_register_map import SolArkRegisterMap


@pytest.mark.asyncio
async def test_register_map_values_are_instance_specific() -> None:
    """Ensure shared register entry metadata does not share stored values."""
    runtime_data_1 = Mock()
    runtime_data_2 = Mock()
    values_1 = RegisterMapValues()
    values_2 = RegisterMapValues()

    map_1 = SolArkRegisterMap(runtime_data_1, values_1)
    map_2 = SolArkRegisterMap(runtime_data_2, values_2)

    entry_1 = SolArkRegisterMap.SN
    entry_2 = SolArkRegisterMap.SN

    assert entry_1 is entry_2

    map_1.values.set(entry_1, "inverter-1")
    map_2.values.set(entry_2, "inverter-2")

    assert map_1.values.get(entry_1) == "inverter-1"
    assert map_2.values.get(entry_2) == "inverter-2"
