"""
HTPC number entities: system volume and channel entry.

:copyright: (c) 2026 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

import logging
import math
from typing import Any

from ucapi import StatusCodes, number
from ucapi_framework import NumberEntity

from uc_intg_htpc.config import HTCPConfig
from uc_intg_htpc.const import STATE_ON
from uc_intg_htpc.device import HTCPDevice

_LOG = logging.getLogger(__name__)

VOLUME_MIN = 0
VOLUME_MAX = 100
CHANNEL_MIN = 0
CHANNEL_MAX = 9999


def _as_number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return value


class _HTCPNumber(NumberEntity):
    """Shared command handling for integer-valued HTPC numbers."""

    def __init__(
        self,
        entity_id: str,
        name: str,
        device: HTCPDevice,
        minimum: int,
        maximum: int,
        attributes: dict[str, Any],
        options: dict[str, Any],
        **kwargs: Any,
    ) -> None:
        self._device = device
        self._minimum = minimum
        self._maximum = maximum
        super().__init__(
            entity_id,
            name,
            [],
            attributes,
            options={
                number.Options.MIN: minimum,
                number.Options.MAX: maximum,
                number.Options.STEP: 1,
                number.Options.DECIMALS: 0,
                **options,
            },
            cmd_handler=self._handle_command,
            **kwargs,
        )
        self.subscribe_to_device(device)

    def _current(self) -> int | None:
        raise NotImplementedError

    async def _apply(self, value: int) -> bool:
        raise NotImplementedError

    def _clamp(self, value: float) -> int:
        return int(min(max(round(value), self._minimum), self._maximum))

    async def _handle_command(
        self, entity: Any, cmd_id: str, params: dict[str, Any] | None
    ) -> StatusCodes:
        params = params or {}
        if cmd_id == number.Commands.SET_VALUE:
            requested = _as_number(params.get("value"))
            if requested is None:
                return StatusCodes.BAD_REQUEST
            target = self._clamp(requested)
        elif cmd_id in (number.Commands.INCREMENT, number.Commands.DECREMENT):
            step = _as_number(params.get("step", 1))
            if step is None or step <= 0:
                return StatusCodes.BAD_REQUEST
            current = self._current()
            if current is None:
                return StatusCodes.SERVICE_UNAVAILABLE
            delta = step if cmd_id == number.Commands.INCREMENT else -step
            target = self._clamp(current + delta)
        else:
            return StatusCodes.NOT_IMPLEMENTED
        return StatusCodes.OK if await self._apply(target) else StatusCodes.SERVER_ERROR


class HTCPVolumeNumber(_HTCPNumber):
    """System volume of the HTPC, read back from the agent."""

    def __init__(self, config: HTCPConfig, device: HTCPDevice) -> None:
        super().__init__(
            f"number.{config.identifier}.volume",
            f"{config.name} Volume",
            device,
            VOLUME_MIN,
            VOLUME_MAX,
            {number.Attributes.STATE: number.States.UNKNOWN, number.Attributes.VALUE: None},
            {number.Options.UNIT: "%", number.Options.DISPLAY_MODE: number.DisplayMode.SLIDER},
            device_class=number.DeviceClasses.AUDIO_LEVEL,
        )

    def _current(self) -> int | None:
        return self._device.volume

    async def _apply(self, value: int) -> bool:
        return await self._device.set_volume(value)

    async def sync_state(self) -> None:
        if self._device.state != STATE_ON:
            self.update({
                number.Attributes.STATE: number.States.UNAVAILABLE,
                number.Attributes.VALUE: None,
            })
            return
        self.update({
            number.Attributes.STATE: number.States.ON,
            number.Attributes.VALUE: self._device.volume,
        })


class HTCPChannelNumber(_HTCPNumber):
    """Number entry sent as digit key presses; the HTPC cannot report the channel back."""

    def __init__(self, config: HTCPConfig, device: HTCPDevice) -> None:
        super().__init__(
            f"number.{config.identifier}.channel",
            f"{config.name} Number Entry",
            device,
            CHANNEL_MIN,
            CHANNEL_MAX,
            {number.Attributes.STATE: number.States.UNKNOWN},
            {number.Options.READABLE: False, number.Options.DISPLAY_MODE: number.DisplayMode.STEPPER},
        )

    def _current(self) -> int | None:
        return self._device.last_channel

    async def _apply(self, value: int) -> bool:
        return await self._device.send_channel(value)

    async def sync_state(self) -> None:
        state = number.States.ON if self._device.state == STATE_ON else number.States.UNAVAILABLE
        self.update({number.Attributes.STATE: state})


def create_numbers(config: HTCPConfig, device: HTCPDevice) -> list[NumberEntity]:
    return [HTCPVolumeNumber(config, device), HTCPChannelNumber(config, device)]
