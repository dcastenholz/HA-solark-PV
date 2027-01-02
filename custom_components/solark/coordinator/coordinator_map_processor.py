"""Post-process values for SolArk register, sensor, and metrics maps."""

import logging

from ..data import SolArkData
from ..map.map import Map
from ..map.register_map import RegisterMap
from ..map.sensor_map import SensorMap

_LOGGER = logging.getLogger(__name__)


class CoordinatorMapProcessor:
    """Run post-processing pipelines for SolArk maps."""

    register_maps: list[RegisterMap]

    sensor_maps: list[SensorMap]

    metrics_maps: list[Map]

    def __init__(self, runtime_data: SolArkData):
        """Initialize the processor with maps from runtime data."""
        self.register_maps = [runtime_data.register_map]
        self.sensor_maps = [runtime_data.calculated_sensor_map]
        self.metrics_maps = [runtime_data.metrics_map]

    def post_process(self) -> bool:
        """Process register and calculated sensor maps."""

        # Process the register map first, as the calculated sensor map may depend on values from the register map.
        pipeline_ok = True
        try:
            for register_map in self.register_maps:
                # Post-process the register map entries after reading the raw values from the inverter.
                # TODO - Handle case where the dependency registers were not read. Value is None
                for entry in register_map:
                    entry.process_sensor_value(register_map.runtime_data)

                _LOGGER.debug("Post-processing completed: register entries=%d", register_map.length)

        except Exception:
            pipeline_ok = False
            _LOGGER.exception("Unexpected error post-processing register map.")

        # Post-process the calculated sensor map entries after processing the register map, as they may depend on values from the register map.
        if pipeline_ok:
            try:
                for sensor_map in self.sensor_maps:
                    for entry in sensor_map:
                        entry.process_sensor_value(sensor_map.runtime_data)

                    _LOGGER.debug("Post-processing completed: calculated sensor entries=%d", sensor_map.length)

            except Exception:
                pipeline_ok = False
                _LOGGER.exception("Unexpected error post-processing calculated sensor map.")

        return pipeline_ok

    def post_process_metrics_maps(self) -> bool:
        """Process metrics maps."""

        # Post-process the metrics map entries after processing everything else.
        # We need the values for the metrics to be set after all processing, because they shop processing performance.
        pipeline_ok = True
        try:
            for map in self.metrics_maps:
                for entry in map:
                    entry.process_sensor_value(map.runtime_data)
        except Exception:
            pipeline_ok = False
            _LOGGER.exception("Unexpected error post processing metrics map data.")
        return pipeline_ok
