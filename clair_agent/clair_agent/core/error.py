# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""RunError: why a run failed, and what to do about it."""

from dataclasses import dataclass
from enum import Enum


class ErrorCode(Enum):
    """The kind of failure. Compare this in code; the texts of a RunError may change."""

    NO_PLAN = 'NO_PLAN'            # the Planner found no way to the goal
    NO_SKILL = 'NO_SKILL'          # the robot cannot carry out the Action
    SKILL_FAILED = 'SKILL_FAILED'  # a Skill failed while carrying out an Action


@dataclass(frozen=True)
class RunError:
    """What a failed run reports, in ``RunReport.error``."""

    code: ErrorCode
    message: str  # what went wrong
    cause: str    # why it went wrong, as far as the Agent knows
    hint: str     # what to check or change

    def __str__(self) -> str:
        return (f'  code:    {self.code.value}\n'
                f'  message: {self.message}\n'
                f'  cause:   {self.cause}\n'
                f'  hint:    {self.hint}')
