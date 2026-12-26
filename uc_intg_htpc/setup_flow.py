"""
HTPC setup flow for device configuration.

:copyright: (c) 2026 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

import logging
from typing import Any

from ucapi import RequestUserInput
from ucapi_framework import BaseSetupFlow

from uc_intg_htpc.client import HTCPClient
from uc_intg_htpc.config import HTCPConfig

_LOG = logging.getLogger(__name__)


class HTCPSetupFlow(BaseSetupFlow[HTCPConfig]):
    """Setup flow for HTPC System Monitor integration."""

    def get_manual_entry_form(self) -> RequestUserInput:
        return RequestUserInput(
            {"en": "HTPC System Monitor Setup"},
            [
                {
                    "id": "name",
                    "label": {"en": "Device Name"},
                    "field": {"text": {"value": "HTPC"}},
                },
                {
                    "id": "host",
                    "label": {"en": "HTPC IP Address"},
                    "field": {"text": {"value": ""}},
                },
                {
                    "id": "enable_hardware_monitoring",
                    "label": {"en": "Hardware Monitoring"},
                    "field": {
                        "dropdown": {
                            "value": "enabled",
                            "items": [
                                {
                                    "id": "enabled",
                                    "label": {"en": "Enabled (Requires LibreHardwareMonitor)"},
                                },
                                {
                                    "id": "disabled",
                                    "label": {"en": "Disabled (Remote Control Only)"},
                                },
                            ],
                        }
                    },
                },
                {
                    "id": "temperature_unit",
                    "label": {"en": "Temperature Unit"},
                    "field": {
                        "dropdown": {
                            "value": "celsius",
                            "items": [
                                {"id": "celsius", "label": {"en": "Celsius"}},
                                {"id": "fahrenheit", "label": {"en": "Fahrenheit"}},
                            ],
                        }
                    },
                },
                {
                    "id": "channel_enter",
                    "label": {"en": "Press Enter after channel digits"},
                    "field": {
                        "dropdown": {
                            "value": "enabled",
                            "items": [
                                {"id": "enabled", "label": {"en": "Enabled"}},
                                {"id": "disabled", "label": {"en": "Disabled"}},
                            ],
                        }
                    },
                },
                {
                    "id": "enable_trackpad",
                    "label": {"en": "Trackpad web view (needs HTPC Agent 3.2.0+, firmware 2.14.0+)"},
                    "field": {
                        "dropdown": {
                            "value": "enabled",
                            "items": [
                                {"id": "enabled", "label": {"en": "Enabled"}},
                                {"id": "disabled", "label": {"en": "Disabled"}},
                            ],
                        }
                    },
                },
                {
                    "id": "trackpad_key",
                    "label": {"en": "Trackpad key (optional, same as trackpad_key.txt on the HTPC)"},
                    "field": {"text": {"value": ""}},
                },
                {
                    "id": "mac_address",
                    "label": {"en": "MAC Address (Optional - for Wake-on-LAN)"},
                    "field": {"text": {"value": ""}},
                },
            ],
        )

    async def query_device(
        self, input_values: dict[str, Any]
    ) -> HTCPConfig | RequestUserInput:
        host = input_values.get("host", "").strip()
        if not host:
            raise ValueError("HTPC IP address is required")

        name = input_values.get("name", "HTPC").strip()
        enable_hw = input_values.get("enable_hardware_monitoring", "enabled") == "enabled"
        temp_unit = input_values.get("temperature_unit", "celsius")
        mac = input_values.get("mac_address", "").strip()
        channel_enter = input_values.get("channel_enter", "enabled") == "enabled"
        enable_trackpad = input_values.get("enable_trackpad", "enabled") == "enabled"
        trackpad_key = input_values.get("trackpad_key", "").strip()

        config = HTCPConfig(
            identifier=f"htpc_{host.replace('.', '_')}",
            name=name,
            host=host,
            enable_hardware_monitoring=enable_hw,
            temperature_unit=temp_unit,
            mac_address=mac,
            channel_enter=channel_enter,
            enable_trackpad=enable_trackpad,
            trackpad_key=trackpad_key,
        )

        client = HTCPClient(config)
        try:
            if enable_hw:
                result = await client.test_lhm()
                if not result["success"]:
                    raise ValueError(
                        f"Cannot connect to LibreHardwareMonitor at {host}:{config.port}: "
                        f"{result.get('error', 'Unknown error')}"
                    )
                _LOG.info("LHM connection test passed with %d sensors", result.get("sensor_count", 0))

            agent_ok = await client.test_agent()
            if agent_ok:
                _LOG.info("HTPC Agent is reachable")
                if enable_trackpad and "trackpad" not in await client.get_agent_capabilities():
                    _LOG.warning("HTPC Agent is older than 3.2.0, update it to use the trackpad")
            else:
                _LOG.warning("HTPC Agent not detected (remote commands may not work)")
        finally:
            await client.close()

        _LOG.info("Setup complete: %s at %s (hw_monitoring=%s)", name, host, enable_hw)
        return config
