import json,os,unittest
from unittest import mock
from fastapi.testclient import TestClient
from main import app
from mobility import cco_chat

client=TestClient(app)
def post(text="oi",**ctx):
    return client.post("/v1/operations/chat",json={"messages":[{"role":"user","content":text}],"context":ctx})
NOKEY={"LLM_API_KEY":"","DEEPSEEK_API_KEY":""}

class Tests(unittest.TestCase):
    def test_validation(self):
        self.assertEqual(client.post("/v1/operations/chat",json={"messages":[]}).status_code,422)
        self.assertEqual(client.post("/v1/operations/chat",json={"messages":[{"role":"assistant","content":"x"}]}).status_code,422)
        self.assertEqual(post("x"*2001).status_code,422)
        self.assertEqual(post("oi",day="2026-01-01").status_code,422)
        self.assertEqual(post("oi",episode_id="zz").status_code,422)
    def test_local_without_key(self):
        with mock.patch.dict(os.environ,NOKEY),mock.patch.object(cco_chat,"_load_env"):
            r=post("Quais linhas estão piores?");self.assertEqual(r.status_code,200)
            d=r.json();self.assertEqual(d["mode"],"local");self.assertIn("linha",d["answer"]);self.assertTrue(d["notice"])
            self.assertEqual(d["tools_used"][0]["name"],"list_rankings")
    def test_local_line_and_open(self):
        with mock.patch.dict(os.environ,NOKEY),mock.patch.object(cco_chat,"_load_env"):
            d=post("mostre a linha 483 no mapa").json()
            self.assertIn("Linha 483",d["answer"]);self.assertEqual(d["actions"],[{"type":"open_line","line":"483"}])
    def test_llm_tool_loop(self):
        replies=[{"content":"","tool_calls":[{"id":"1","function":{"name":"line_profile","arguments":json.dumps({"line":"483"})}},{"id":"2","function":{"name":"open_line","arguments":json.dumps({"line":"483"})}},{"id":"3","function":{"name":"nope","arguments":"{}"}}]},{"content":"A linha 483 tem indícios."}]
        seen=[]
        def fake(key,base,model,messages):
            seen.append(list(messages));return replies[len(seen)-1]
        with mock.patch.dict(os.environ,{"LLM_API_KEY":"k"}),mock.patch.object(cco_chat,"_complete",fake):
            d=post("A 483 piorou?",line="483").json()
        self.assertEqual(d["mode"],"llm");self.assertEqual(d["answer"],"A linha 483 tem indícios.")
        self.assertEqual([t["name"] for t in d["tools_used"]],["line_profile","open_line","nope"])
        self.assertEqual(d["actions"],[{"type":"open_line","line":"483"}])
        tool_msgs=[m for m in seen[1] if m["role"]=="tool"];self.assertEqual(len(tool_msgs),3)
        self.assertIn("historical_line_profile",tool_msgs[0]["content"]);self.assertIn("inválida",tool_msgs[2]["content"])
        self.assertIn('"line": "483"',seen[0][0]["content"])
    def test_llm_failure_falls_back(self):
        with mock.patch.dict(os.environ,{"LLM_API_KEY":"k"}),mock.patch.object(cco_chat,"_complete",side_effect=OSError("down")):
            d=post("linha 483").json()
        self.assertEqual(d["mode"],"local");self.assertIn("indisponível",d["notice"])
    def test_env_local_is_loaded(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/".env.local").write_text("# c\nDEEPSEEK_API_KEY=\"abc\"\nLLM_MODEL=m1\n",encoding="utf-8")
            (Path(d)/".env").write_text("LLM_MODEL=m2\n",encoding="utf-8")
            with mock.patch.dict(os.environ,{},clear=False),mock.patch.object(cco_chat,"_env_files",lambda:[Path(d)/".env.local",Path(d)/".env"]):
                os.environ.pop("DEEPSEEK_API_KEY",None);os.environ.pop("LLM_API_KEY",None);os.environ.pop("LLM_MODEL",None)
                key,_,model=cco_chat._cfg()
                self.assertEqual((key,model),("abc","m1"))
    def test_tool_errors_are_data(self):
        a=[];self.assertIn("error",cco_chat.run_tool("review_guidance",{"id":"0"*24},a))
        self.assertIn("error",cco_chat.run_tool("planning_profile",{"line":"1"},a))
        self.assertEqual(cco_chat.run_tool("list_rankings",{"limit":3},a)["items"].__len__(),3)
if __name__=="__main__":unittest.main()
