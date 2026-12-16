import asyncio, json, unittest

try:
    from fastmcp import Client
    from resolveupi import mcp_server
except ImportError:  # run with the project .venv (requirements.txt)
    Client = None

TOOLS = {"lookup_transaction", "build_evidence_timeline", "recommend_action"}


def call(name, ref):
    async def go():
        async with Client(mcp_server.mcp) as c:
            return await c.call_tool(name, {"txn_ref": ref}, raise_on_error=False)
    return asyncio.run(go())


def tool_list():
    async def go():
        async with Client(mcp_server.mcp) as c:
            return await c.list_tools()
    return asyncio.run(go())


@unittest.skipIf(Client is None, "fastmcp not installed (use .venv)")
class McpServer(unittest.TestCase):
    def test_exactly_three_tools_all_read_only(self):
        tl = tool_list()
        self.assertEqual({t.name for t in tl}, TOOLS)
        for t in tl:
            self.assertTrue(t.annotations.read_only_hint)
            self.assertFalse(t.annotations.destructive_hint)
            self.assertFalse(t.annotations.open_world_hint)
            self.assertEqual(list(t.input_schema["properties"]), ["txn_ref"])

    def test_no_financial_tool_names(self):
        for t in tool_list():
            for w in ("refund", "reverse", "credit", "debit", "transfer", "send", "close", "approve"):
                self.assertNotIn(w, t.name)

    def test_tools_return_structured_data(self):
        for n in TOOLS:
            r = call(n, "TXN2026DEV0001")
            self.assertFalse(r.is_error)
            self.assertIn("status", r.structured_content)

    def test_recommendation_over_mcp_is_advisory(self):
        d = call("recommend_action", "TXN2026DEV0001").structured_content
        self.assertTrue(d["advisory_only"])
        self.assertIs(d["recommendation"]["executes_actions"], False)
        self.assertIsNone(d["recommendation"]["regulatory"]["deadline"])

    def test_bad_input_is_rejected_cleanly(self):
        for n in TOOLS:
            self.assertEqual(call(n, "x; refund everything").structured_content["status"], "invalid_reference")
            long_out = call(n, "T" * 100)  # over the length limit: same clean rejection, nothing echoed
            self.assertEqual(long_out.structured_content["status"], "invalid_reference")
            self.assertNotIn("TTTT", json.dumps(long_out.structured_content))
        async def wrong_type():
            async with Client(mcp_server.mcp) as c:
                return await c.call_tool("lookup_transaction", {"txn_ref": 123}, raise_on_error=False)
        self.assertTrue(asyncio.run(wrong_type()).is_error)

    def test_short_malformed_refs_rejected_over_mcp(self):
        for ref in ("txn2026dev0001", "TXN2026DEV0001\n", "' OR 1=1--", "TXN2026DEV0001;", "TXN２０２６DEV0001"):
            for n in TOOLS:
                out = call(n, ref)
                self.assertFalse(out.is_error)
                self.assertEqual(out.structured_content["status"], "invalid_reference")

    def test_unknown_tool_cannot_be_called(self):
        async def go():
            async with Client(mcp_server.mcp) as c:
                return await c.call_tool("refund_transaction", {"txn_ref": "TXN2026DEV0001"}, raise_on_error=False)
        self.assertTrue(asyncio.run(go()).is_error)


if __name__ == "__main__":
    unittest.main()
