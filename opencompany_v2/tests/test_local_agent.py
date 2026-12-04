import unittest
from unittest.mock import Mock

from opencompany.agent import AgentProfile
from opencompany.local_agent import LocalModelAgent
from opencompany.local_models import LocalGeneration


class LocalModelAgentTests(unittest.TestCase):
    def test_executes_with_local_runtime_and_returns_reviewable_draft(self):
        runtime = Mock()
        runtime.generate.return_value = LocalGeneration(
            "A useful draft", "/models/test.gguf", 0.25
        )
        profile = AgentProfile(
            role_key="research_specialist",
            mission="Research customer demand",
            capabilities=("research", "analysis"),
            prohibited_actions=("publish", "spend"),
        )
        agent = LocalModelAgent(profile, runtime)
        result = agent.execute(
            task_id="task-1",
            title="Assess demand",
            description="Evaluate evidence for a product opportunity.",
        )
        self.assertEqual(result["status"], "draft_for_owner_review")
        self.assertEqual(result["output"], "A useful draft")
        self.assertTrue(result["review_required"])
        self.assertFalse(result["external_actions_performed"])
        prompt = runtime.generate.call_args.args[0]
        self.assertIn("PROHIBITED ACTIONS: publish, spend", prompt)
        self.assertIn("TASK ID: task-1", prompt)

    def test_uses_only_approved_memory(self):
        runtime = Mock()
        runtime.generate.return_value = LocalGeneration("draft", "/m.gguf", 0.1)
        brain = Mock()
        brain.recall.return_value = [{"topic": "pricing", "content": "Use verified quotes"}]
        profile = AgentProfile("analyst", "Analyze", ("analysis",))
        result = LocalModelAgent(profile, runtime, brain=brain).execute(
            task_id="t", title="Analysis", description="Review.", memory_query="pricing"
        )
        brain.recall.assert_called_once_with("pricing", scope="company", limit=5)
        self.assertEqual(result["memory_items_used"], 1)
        self.assertIn("Use verified quotes", runtime.generate.call_args.args[0])

    def test_rejects_empty_task(self):
        runtime = Mock()
        profile = AgentProfile("analyst", "Analyze", ("analysis",))
        agent = LocalModelAgent(profile, runtime)
        with self.assertRaises(ValueError):
            agent.execute(task_id="", title="Task", description="Details")
        runtime.generate.assert_not_called()


    def test_registers_as_capability_scoped_draft_only_skill(self):
        from opencompany.skills import SkillRegistry
        from opencompany.local_agent import register_local_model_skill

        runtime = Mock()
        runtime.generate.return_value = LocalGeneration("draft", "/models/local.gguf", 0.2)
        profile = AgentProfile("writer", "Prepare internal drafts", ("local_inference",))
        agent = LocalModelAgent(profile, runtime)
        registry = SkillRegistry()
        skill = register_local_model_skill(registry, agent)
        self.assertEqual(skill.allowed_actions, ("create_draft",))
        self.assertEqual(skill.required_capabilities, ("local_inference",))
        result = registry.execute(
            skill.key, "create_draft",
            {"task_id": "task-2", "title": "Draft", "description": "Prepare a report"},
        )
        self.assertEqual(result.output["status"], "draft_for_owner_review")
        self.assertFalse(result.output["external_actions_performed"])



    def test_uses_only_explicitly_approved_runtime_memory(self):
        runtime = Mock()
        runtime.generate.return_value = LocalGeneration("draft", "/m.gguf", 0.1)
        profile = AgentProfile("analyst", "Analyze", ("local_inference",))
        agent = LocalModelAgent(profile, runtime)
        agent.execute(
            task_id="t", title="Analysis", description="Review.",
            approved_memory_context=[
                {"topic": "approved", "content": "Verified fact", "approval": "approved"},
                {"topic": "proposed", "content": "Unreviewed claim", "approval": "proposed"},
            ],
        )
        prompt = runtime.generate.call_args.args[0]
        self.assertIn("Verified fact", prompt)
        self.assertNotIn("Unreviewed claim", prompt)

if __name__ == "__main__":
    unittest.main()
