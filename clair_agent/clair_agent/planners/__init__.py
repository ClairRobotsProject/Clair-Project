# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Planners: find a Policy that leads from a State to a goal. No ROS.

Add one: subclass ``core.Planner`` and implement ``get_policy(state, goal)``, returning a
Policy from ``policies/``, or None if the goal cannot be reached. In the same file, subclass
``core.PlannerFactory`` to create the Planner, its StateEstimator and the goal. Then add the
factory to PLANNERS in ``main.py``.
"""

from .dance import DancePlanner, DancePlannerFactory

__all__ = ['DancePlanner', 'DancePlannerFactory']
