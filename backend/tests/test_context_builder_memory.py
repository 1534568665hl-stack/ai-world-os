import unittest
from unittest.mock import MagicMock, patch

from backend.core.context_builder import ContextBuilder
from backend.core.prompt_builder import PromptBuilder


class ContextBuilderMemoryTest(unittest.TestCase):

    def test_player_and_npc_memories_and_world_events_reach_prompt(self):
        memory_manager = MagicMock()
        memory_manager.load_conversation.return_value = []
        memory_manager.load_entity_memory.side_effect = lambda entity_id: (
            [{"content": "PLAYER_FACT"}]
            if entity_id == "player"
            else [{"content": "NPC_FACT"}]
        )

        relation_manager = MagicMock()
        relation_manager.get_relations.return_value = []

        relation_updater = MagicMock()
        relation_updater.load_runtime_relation.return_value = {}

        event_memory_manager = MagicMock()
        event_memory_manager.get_recent_events.return_value = [
            {"event_type": "chat", "time": "2026-08-08T08:00:00"}
        ]

        world_event_manager = MagicMock()
        world_event_manager.get_recent_events.return_value = [
            {
                "event_type": "daily",
                "date": "2026-08-09",
                "world_time": "2026-08-09T08:00:00",
            }
        ]

        schedule_manager = MagicMock()
        schedule_manager.get_current_state.return_value = {
            "npc_id": "N_Momo",
            "activity": "work",
            "location": "L_Warm_Corner",
        }

        with patch("backend.core.context_builder.MemoryManager", return_value=memory_manager), \
             patch("backend.core.context_builder.RelationManager", return_value=relation_manager), \
             patch("backend.core.context_builder.RelationUpdater", return_value=relation_updater), \
             patch("backend.core.context_builder.EventMemoryManager", return_value=event_memory_manager), \
             patch("backend.core.context_builder.WorldEventManager", return_value=world_event_manager), \
             patch("backend.core.context_builder.ScheduleManager", return_value=schedule_manager):
            context = ContextBuilder().build(
                {
                    "message": "你好",
                    "current_location": "L_Warm_Corner",
                    "active_npc": ["N_Momo"],
                    "world_time": {
                        "world_time": "2026-08-09T09:00:00",
                        "day_period": "morning",
                    },
                },
                {
                    "location": [],
                    "npc": [],
                    "item": [],
                    "rule": [],
                },
            )

        self.assertEqual(
            [event["event_type"] for event in context["events"]],
            ["chat", "daily"],
        )
        self.assertEqual(
            context["memory"]["player_long_term"][0]["content"],
            "PLAYER_FACT",
        )
        self.assertEqual(
            context["memory"]["npc_long_term"][0]["memory"]["content"],
            "NPC_FACT",
        )

        prompt = PromptBuilder().build(context)
        self.assertIn("玩家长期记忆", prompt)
        self.assertIn("NPC长期记忆", prompt)
        self.assertIn("PLAYER_FACT", prompt)
        self.assertIn("NPC_FACT", prompt)
        self.assertIn('"event_type": "daily"', prompt)


if __name__ == "__main__":
    unittest.main()
