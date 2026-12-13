# Copyright 2026 Technion Research and Development Foundation Ltd.
# SPDX-License-Identifier: Apache-2.0

"""Policies: the algorithms. Add yours here. No ROS.

Add one: subclass ``core.Policy`` and implement ``get_action(observation)``, returning
an Action from ``actions/`` or None when done. Then add it to POLICIES in ``main.py``.
"""

from .dance import ScriptedDancePolicy, parse_choreography

__all__ = ['ScriptedDancePolicy', 'parse_choreography']
