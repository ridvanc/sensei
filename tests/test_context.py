"""Project map and context routing (gate.py map, context). Run: python3 -m unittest discover -s tests

The fixture is a small .NET API + React app with unrelated modules around it, so each
scenario can check both what is selected and what is left out.
"""

import datetime
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_gate import GREEN, Repo, sh  # noqa: E402

FILES = {
    "src/Api/Controllers/OrdersController.cs":
        "public class OrdersController { private readonly OrderService _s; "
        "public OrderDto Get(int id) => _s.Get(id); }\n",
    "src/Api/Controllers/CustomersController.cs":
        "public class CustomersController { private readonly CustomerService _s; "
        "public CustomerDto Get(int id) => _s.Get(id); }\n",
    "src/Api/Controllers/InvoicesController.cs": "public class InvoicesController { InvoiceService s; }\n",
    "src/Contracts/OrderDto.cs": "public record OrderDto(int Id, decimal Total, OrderStatus Status);\n",
    "src/Contracts/CustomerDto.cs": "public record CustomerDto(int Id, string Name);\n",
    "src/Contracts/InvoiceDto.cs": "public record InvoiceDto(int Id);\n",
    "src/Contracts/CreateOrderRequest.cs": "public record CreateOrderRequest(int CustomerId);\n",
    "src/Domain/Order.cs": "public class Order { public OrderStatus Status { get; set; } }\n",
    "src/Domain/OrderStatus.cs": "public enum OrderStatus { Open, Shipped }\n",
    "src/Domain/Customer.cs": "public class Customer { public string Name { get; set; } }\n",
    "src/Domain/Invoice.cs": "public class Invoice { }\n",
    "src/Application/Services/OrderService.cs":
        "public class OrderService { OrderRepository r; public OrderDto Get(int id) => null; }\n",
    "src/Application/Services/CustomerService.cs": "public class CustomerService { AppDbContext db; }\n",
    "src/Application/Services/InvoiceService.cs": "public class InvoiceService { }\n",
    "src/Application/Services/ReportService.cs": "public class ReportService { }\n",
    "src/Infrastructure/AppDbContext.cs": "public class AppDbContext { }\n",
    "src/Infrastructure/Repositories/OrderRepository.cs": "public class OrderRepository { AppDbContext db; }\n",
    "src/Infrastructure/Repositories/InvoiceRepository.cs": "public class InvoiceRepository { }\n",
    "src/Infrastructure/Repositories/CustomerRepository.cs": "public class CustomerRepository { }\n",
    "src/Api/Api.csproj": '<Project><ItemGroup><PackageReference Include="MediatR" Version="12" />'
                          "</ItemGroup></Project>\n",
    "tests/Api.Tests/OrdersControllerTests.cs": "public class OrdersControllerTests { }\n",
    "tests/Api.Tests/InvoicesControllerTests.cs": "public class InvoicesControllerTests { }\n",
    "web/package.json": json.dumps({"dependencies": {"react": "19", "@tanstack/react-query": "5"}}),
    "web/src/components/OrderTable.tsx":
        "import { DataTable } from './DataTable'\nimport { fetchOrders } from '../api/orders'\n"
        "export function OrderTable() { return <DataTable rows={[]} /> }\n",
    "web/src/components/DataTable.tsx": "export function DataTable(p: any) { return null }\n",
    "web/src/components/CustomerCard.tsx":
        "import { fetchCustomer } from '../api/customers'\nexport function CustomerCard() { return null }\n",
    "web/src/components/InvoiceList.tsx": "export function InvoiceList() { return null }\n",
    "web/src/components/ReportChart.tsx": "export function ReportChart() { return null }\n",
    "web/src/components/OrderTable.test.tsx": "test('renders', () => { expect(1).toBe(1) })\n",
    "web/src/api/orders.ts": "export async function fetchOrders() { return [] }\n",
    "web/src/api/customers.ts": "export async function fetchCustomer() { return {} }\n",
    "web/src/api/invoices.ts": "export async function fetchInvoices() { return [] }\n",
    "web/src/hooks/useOrders.ts": "import { fetchOrders } from '../api/orders'\nexport const useOrders = () => fetchOrders\n",
    "web/src/hooks/useInvoices.ts": "export const useInvoices = () => null\n",
}

UNRELATED = ("Invoice", "Report")


def app(config=GREEN, with_map=True):
    r = Repo(config)
    for rel, text in FILES.items():
        r.write(rel, text)
    sh(r.root, "git", "add", "-A")
    sh(r.root, "git", "commit", "-q", "-m", "app")
    if with_map:
        code, _, err = r.tool("map", "--write")
        assert code == 0, err
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "map")
    return r


def context(r, task):
    code, out, err = r.tool("context", task, "--json")
    assert code == 0, err
    sel = json.loads(out)
    files = [p for p, _ in sel["files"]]
    loaded = files + [d for d, _ in sel["deps"]] + sel["tests"] + [p for _, p, _ in sel["references"]]
    return sel, files, loaded


class Map(unittest.TestCase):
    def test_draft_has_layers_patterns_deps(self):
        r = app()
        with open(os.path.join(r.root, ".sensei", "project.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertLessEqual(len(text.splitlines()), 60)
        self.assertIn("- Api: src/Api/**", text)
        self.assertIn("web/**", text)
        self.assertRegex(text, r"- dto: src/Contracts/\w+\.cs")
        self.assertRegex(text, r"- endpoint: src/Api/Controllers/\w+\.cs")
        self.assertRegex(text, r"- component: web/src/components/\w+\.tsx")
        self.assertIn("MediatR", text)
        self.assertIn("react", text)
        self.assertEqual(json.loads(r.tool("map", "--check")[1])["map"], "ok")

    def test_write_never_regenerates(self):
        r = app()
        path = os.path.join(r.root, ".sensei", "project.md")
        with open(path, "a", encoding="utf-8") as f:
            f.write("- hand-written note\n")
        code, _, err = r.tool("map", "--write")
        self.assertEqual(code, 3)
        with open(path, encoding="utf-8") as f:
            self.assertIn("hand-written note", f.read())


class Scenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = app()

    def assertNoUnrelated(self, loaded):
        for p in loaded:
            for word in UNRELATED:
                self.assertNotIn(word, p)

    def test_small_dto_change(self):
        sel, files, loaded = context(self.r, "add a discount field to OrderDto")
        self.assertEqual(files[0], "src/Contracts/OrderDto.cs")
        self.assertIn("src/Domain/OrderStatus.cs", [d for d, _ in sel["deps"]])
        # The dto pattern reference is either shown, or it is the target file itself.
        with open(os.path.join(self.r.root, ".sensei", "project.md"), encoding="utf-8") as f:
            dto_ref = [l.split(": ", 1)[1].split(" ")[0] for l in f if l.startswith("- dto: ")][0]
        self.assertTrue("dto" in [k for k, _, _ in sel["references"]] or dto_ref in files)
        self.assertNoUnrelated(loaded)
        self.assertLessEqual(len(loaded), 10)

    def test_react_component_change(self):
        sel, files, loaded = context(self.r, "add a status column to the order table")
        self.assertEqual(files[0], "web/src/components/OrderTable.tsx")
        near = files + [d for d, _ in sel["deps"]]
        self.assertIn("web/src/components/DataTable.tsx", near)
        self.assertIn("web/src/api/orders.ts", near)
        self.assertEqual([k for k, _, _ in sel["references"]], [])  # DataTable already shows the pattern
        self.assertIn("web/src/components/OrderTable.test.tsx", sel["tests"])
        self.assertNoUnrelated(loaded)

    def test_backend_api_change(self):
        sel, files, loaded = context(self.r, "add an endpoint to cancel an order")
        self.assertIn("endpoint", sel["kinds"])
        self.assertEqual(files[0], "src/Api/Controllers/OrdersController.cs")
        self.assertIn("src/Application/Services/OrderService.cs", files + [d for d, _ in sel["deps"]])
        self.assertIn("tests/Api.Tests/OrdersControllerTests.cs", sel["tests"])
        self.assertNoUnrelated(loaded)

    def test_multi_layer(self):
        sel, files, loaded = context(
            self.r, "show the customer's loyalty points on the customer card screen, through the api and the dto")
        for p in ("web/src/components/CustomerCard.tsx", "src/Api/Controllers/CustomersController.cs",
                  "src/Contracts/CustomerDto.cs"):
            self.assertIn(p, files)
        self.assertGreater(len(sel["layers"]), 1)
        self.assertNoUnrelated(loaded)
        self.assertNotIn("src/Contracts/OrderDto.cs", files)

    def test_no_matching_reference(self):
        sel, files, loaded = context(self.r, "add a shipment tracking screen")
        self.assertEqual(files, [])
        self.assertIn("component", [k for k, _, _ in sel["references"]])
        self.assertLessEqual(len(loaded), 3)
        out = self.r.tool("context", "add a shipment tracking screen")[1]
        self.assertIn("no file matches", out)
        self.assertIn("follow these patterns", out)


class Lifecycle(unittest.TestCase):
    def test_missing_map_still_routes(self):
        r = app(with_map=False)
        sel, files, _ = context(r, "add a discount field to OrderDto")
        self.assertFalse(sel["has_map"])
        self.assertEqual(files[0], "src/Contracts/OrderDto.cs")
        self.assertIn("map --write", r.tool("context", "OrderDto")[1])
        self.assertEqual(json.loads(r.tool("status")[1])["project_map"], "missing")
        _, out, _ = r.hook("session-start", {})
        self.assertNotIn("Project map", out)

    def test_no_config_no_state(self):
        r = app(config=None, with_map=False)
        self.assertEqual(r.tool("context", "OrderDto")[0], 0)
        self.assertFalse(os.path.exists(os.path.join(r.root, ".sensei", "state")))

    def test_stale_map_is_reported_not_rebuilt(self):
        r = app()
        path = os.path.join(r.root, ".sensei", "project.md")
        with open(path, encoding="utf-8") as f:
            before = f.read()
        ref = [l.split(": ", 1)[1].split(" ")[0] for l in before.splitlines() if l.startswith("- dto: ")][0]
        sh(r.root, "git", "rm", "-q", ref)
        for i in range(3):
            r.write("billing/Charge%d.cs" % i, "class C%d {}\n" % i)
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "move")
        chk = json.loads(r.tool("map", "--check")[1])
        self.assertEqual(chk["map"], "stale")
        self.assertEqual(chk["missing_refs"], [ref])
        self.assertEqual(chk["unmapped_dirs"], ["billing"])
        _, out, _ = r.hook("session-start", {})
        self.assertIn("Map is stale", out)
        self.assertIn("map is stale", r.tool("context", "OrderDto")[1])
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), before)

    def test_unchanged_files_are_not_reread(self):
        r = app()
        first = r.tool("context", "OrderDto")[1]
        self.assertNotIn("read earlier", first)
        second = r.tool("context", "OrderDto")[1]
        line = [l for l in second.splitlines() if "src/Contracts/OrderDto.cs" in l][0]
        self.assertIn("(read earlier, unchanged)", line)
        r.write("src/Contracts/OrderDto.cs", "public record OrderDto(int Id, decimal Discount);\n")
        third = r.tool("context", "OrderDto")[1]
        line = [l for l in third.splitlines() if "src/Contracts/OrderDto.cs" in l][0]
        self.assertNotIn("read earlier", line)

    def test_compact_forgets_what_was_read(self):
        r = app()
        r.tool("context", "OrderDto")
        r.hook("session-start", {"source": "compact"})
        self.assertNotIn("read earlier", r.tool("context", "OrderDto")[1])

    def test_session_start_points_at_router(self):
        r = app()
        _, out, _ = r.hook("session-start", {})
        self.assertIn("context", out)
        self.assertIn(".sensei/project.md", out)
        self.assertNotIn("## Patterns", out)  # the map itself is not loaded


class Measurement(unittest.TestCase):
    def test_retro_and_metrics_split_by_context(self):
        r = app()
        reads = [os.path.join(r.root, p) for p in
                 ("src/Contracts/OrderDto.cs", "src/Contracts/OrderDto.cs", "src/Domain/Invoice.cs")]
        tr = r.write(".home/t.jsonl", "\n".join(json.dumps({
            "type": "assistant", "timestamp": "2999-01-01T00:00:00Z",
            "message": {"id": "m%d" % i, "usage": {"input_tokens": 100, "output_tokens": 10},
                        "content": [{"type": "tool_use", "id": "t%d" % i, "name": "Read",
                                     "input": {"file_path": p}}]}})
            for i, p in enumerate(reads)) + "\n")
        r.hook("session-start", {"transcript_path": tr})
        r.tool("context", "add a discount field to OrderDto")
        r.edit("src/Contracts/OrderDto.cs", "public record OrderDto(int Id, decimal Discount);\n")
        r.hook("stop", {})
        sh(r.root, "git", "add", "-A")
        sh(r.root, "git", "commit", "-q", "-m", "c", env=r.env({}))

        facts = json.loads(r.tool("retro")[1])
        ctx = facts["context"]
        self.assertTrue(ctx["used"])
        self.assertEqual(ctx["reads"], 3)
        self.assertEqual(ctx["rereads"], 1)
        self.assertEqual(ctx["reads_outside_selection"], 1)  # Invoice.cs
        self.assertLess(ctx["selected_share"], 0.5)
        self.assertEqual(facts["project_map"]["map"], "ok")

        r.tool("retro", "--log", "a | b", "--type", "change")
        with open(os.path.join(r.home, "journal.md"), encoding="utf-8") as f:
            row = f.read().strip()
        self.assertTrue(row.endswith("| a / b | ctx"), row)
        self.assertNotIn("ctx", r.state())

        repo = os.path.basename(r.root)
        today = datetime.date.today().isoformat()
        with open(os.path.join(r.home, "journal.md"), "a", encoding="utf-8") as f:
            f.write("%s | %s | change | small | build,test | 9000 | x | noctx\n" % (today, repo))
            f.write("%s | %s | change | small | build,test | 5000 | old row, no column\n" % (today, repo))
        m = json.loads(r.tool("metrics")[1])
        self.assertEqual(m["work"], 3)
        self.assertEqual(m["tokens_by_context"]["small"]["ctx"]["n"], 1)
        self.assertEqual(m["tokens_by_context"]["small"]["noctx"], {"n": 1, "avg": 9000})


if __name__ == "__main__":
    unittest.main()
