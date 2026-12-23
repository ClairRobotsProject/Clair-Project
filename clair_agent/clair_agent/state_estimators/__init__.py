# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""StateEstimators: work out the State from what the Sensors report. No ROS.

Add one: subclass ``core.StateEstimator`` and implement ``estimate(observation)``,
returning a State from ``states/``.
"""

from .dance import DanceStateEstimator

__all__ = ['DanceStateEstimator']
