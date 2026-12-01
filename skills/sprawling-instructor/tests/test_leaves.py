import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("leaves", Path(__file__).parents[1]/"scripts/leaves.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class LeavesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.nodes = {"a":{"id":"a","label":"A","source_file":"a.py"}, "b":{"id":"b","label":"B","source_file":"b.py"}}
        for name in ("a.py","b.py","obs1","obs2","obs3","proof","hyp","result"):
            (self.root/name).write_text(name,encoding="utf-8")
        self.c = m.connect(self.root/"state.db","project",True)
        self.addCleanup(self.c.close)
    def observe(self, id, nodes, symptom, evidence):
        return m.observe(self.c,self.nodes,self.root,id,nodes,symptom,evidence)
    def resolved(self):
        self.observe("old",["a","b"],"timeout","obs1")
        m.resolve(self.c,self.nodes,self.root,"old","cause","fix","proof",["b.py"])
    def test_graph_first(self):
        p = self.root/"graph.json"
        p.write_text('{"nodes":[]}')
        with self.assertRaises(ValueError): m.graph(p)
        p.write_text(json.dumps({"nodes":list(self.nodes.values()),"links":[]}))
        self.assertEqual(m.graph(p),self.nodes)
    def test_incident_only(self):
        self.resolved()
        with self.assertRaises(ValueError): m.matches(self.c,self.nodes,self.root,"missing")
        self.observe("new",["a"],"unrelated","obs2")
        self.assertEqual(m.matches(self.c,self.nodes,self.root,"new")["matches"],[])
        with self.assertRaises(ValueError): m.recall(self.c,self.nodes,self.root,"new","old")
    def test_matching_and_no_solution_in_match(self):
        self.resolved()
        self.observe("new",["a","b"]," TIMEOUT ","obs2")
        matches = m.matches(self.c,self.nodes,self.root,"new")
        self.assertEqual(matches["total"],1)
        self.assertTrue(matches["matches"][0]["reuse_candidate"])
        self.assertNotIn("fix",json.dumps(matches))
        self.assertEqual(m.recall(self.c,self.nodes,self.root,"new","old")["solution"],"fix")
    def test_changed_dependency_blocks_reuse(self):
        self.resolved()
        self.observe("new",["a"],"timeout","obs2")
        (self.root/"b.py").write_text("changed")
        self.assertFalse(m.recall(self.c,self.nodes,self.root,"new","old")["reuse_candidate"])
    def test_missing_node_blocks_reuse(self):
        self.resolved()
        self.observe("new",["a"],"timeout","obs2")
        del self.nodes["b"]
        self.assertFalse(m.recall(self.c,self.nodes,self.root,"new","old")["reuse_candidate"])
    def test_project_isolation(self):
        with self.assertRaises(ValueError): m.connect(self.root/"state.db","other")
    def test_attempt_history_and_duplicate(self):
        self.observe("new",["a"],"timeout","obs1")
        m.add_attempt(self.c,self.root,"new","rejected","hyp","result")
        with self.assertRaises(ValueError): m.add_attempt(self.c,self.root,"new","rejected","hyp","result")
    def test_observation_must_exist(self):
        with self.assertRaises(ValueError): self.observe("bad",["a"],"timeout","missing")
    def test_disjoint_nodes(self):
        self.observe("old",["a"],"timeout","obs1")
        self.observe("new",["b"],"timeout","obs2")
        self.assertEqual(m.matches(self.c,self.nodes,self.root,"new")["matches"],[])

    def test_overlay_does_not_expose_solutions(self):
        self.resolved()
        out = m.overlay(self.c,self.nodes)
        self.assertEqual(len(out["nodes"]),1)
        self.assertEqual(len(out["links"]),2)
        self.assertNotIn("fix",json.dumps(out))
    def test_history_is_incident_scoped(self):
        self.observe("old",["a"],"timeout","obs1")
        m.add_attempt(self.c,self.root,"old","rejected","hyp","result")
        self.observe("new",["a"],"timeout","obs2")
        self.assertEqual(m.history(self.c,self.nodes,self.root,"new","old")["total_attempts"],1)
        self.observe("other",["a"],"different","obs3")
        with self.assertRaises(ValueError): m.history(self.c,self.nodes,self.root,"other","old")

if __name__ == "__main__":
    unittest.main()
