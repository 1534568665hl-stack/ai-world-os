class NPCEventGenerator:
    """Generate deterministic daily events from NPC runtime states."""

    NPC_NAMES = {
        "N_Momo": "沫沫",
    }

    LOCATION_NAMES = {
        "L_Warm_Corner": "暖阳角落咖啡店",
        "catnip_apt_302": "猫薄荷公寓302室",
    }

    ACTIVITY_TEXT = {
        "work": "正在{location}工作",
        "rest": "正在{location}休息",
        "sleep": "正在{location}睡觉",
        "eat": "正在{location}用餐",
        "shop": "正在{location}购物",
    }

    def __init__(self):
        self._last_signatures = {}

    def _world_time_value(self, world_time):
        if isinstance(world_time, dict):
            return world_time.get("world_time", "")
        return world_time or ""

    def _date_key(self, world_time):
        value = self._world_time_value(world_time)
        if isinstance(value, str):
            return value[:10]
        return ""

    def _signature(self, state, world_time):
        return (
            state.get("npc_id", ""),
            state.get("activity", ""),
            state.get("location", ""),
            self._date_key(world_time),
        )

    def _description(self, state):
        npc_id = state.get("npc_id", "")
        activity = state.get("activity", "")
        location_id = state.get("location", "")
        npc_name = self.NPC_NAMES.get(npc_id, npc_id)
        location_name = self.LOCATION_NAMES.get(location_id, location_id)
        template = self.ACTIVITY_TEXT.get(
            activity,
            "正在{location}{activity}",
        )
        return "{}{}".format(
            npc_name,
            template.format(location=location_name, activity=activity),
        )

    def generate_event(self, npc_state, world_time=None):
        """Generate one event unless the state is empty or unchanged."""
        state = npc_state or {}
        npc_id = state.get("npc_id", "")
        activity = state.get("activity", "")
        location = state.get("location", "")
        if not npc_id or not activity or not location:
            return None

        signature = self._signature(state, world_time)
        if self._last_signatures.get(npc_id) == signature:
            return None

        self._last_signatures[npc_id] = signature
        event = {
            "npc_id": npc_id,
            "event_type": "daily",
            "activity": activity,
            "location": location,
            "description": self._description(state),
        }

        world_time_value = self._world_time_value(world_time)
        if world_time_value:
            event["world_time"] = world_time_value
            event["date"] = self._date_key(world_time)

        return event

    def generate(self, npc_states, world_time=None):
        """Generate non-duplicate events for all supplied NPC states."""
        events = []
        for npc_state in npc_states or []:
            event = self.generate_event(npc_state, world_time)
            if event:
                events.append(event)
        return events
