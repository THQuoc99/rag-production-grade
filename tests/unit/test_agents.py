import unittest
from unittest.mock import Mock

from app.agents.evidence import decide, Evidence, Outcome
from app.agents.workflow import confirm, prepare, investigate, Read
from app.core.types import Principal
from app.core.errors import Problem


class AgentRules(unittest.TestCase):
    def setUp(self):
        self.actor = Principal("u","tenant","reader",())

    def test_ambiguous(self):
        facts = [Evidence("item","custom","order",1)]
        result = decide({"cause","item"},facts,{"cause"})
        self.assertEqual(result.outcome,Outcome.CLARIFY)
        self.assertTrue(result.affected_by("order",1))
        self.assertEqual(result.missing,("cause",))

    def test_conflicting(self):
        facts = [Evidence("item","custom","order",1),Evidence("item","standard","other",2)]
        self.assertEqual(decide({"item"},facts,set()).outcome,Outcome.CONFLICT)

    def test_bounded_read(self):
        planner, tool = Mock(), Mock()
        planner.choose.return_value = Read("order","A123")
        results = investigate(self.actor,"x",planner,{"order":tool},lambda *args: True)
        self.assertEqual(len(results),1)
        with self.assertRaises(Problem):
            investigate(self.actor,"x",planner,{"order":tool},lambda *args: False)

    def test_confirmation_binding(self):
        service = Mock()
        service.allowed.return_value = True
        item = prepare(service,self.actor,"return","A123","1",{"count":1})
        service.load.return_value = item
        with self.assertRaises(Problem):
            confirm(service,self.actor,item.action_id,"changed")
        service.execute_once.assert_not_called()
        service.execute_once.side_effect = TimeoutError()
        service.reconcile.return_value = "receipt"
        self.assertEqual(confirm(service,self.actor,item.action_id,item.fingerprint),"receipt")
        service.execute_once.assert_called_once()
