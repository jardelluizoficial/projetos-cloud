"""Testes locais. Nenhum acesso à AWS e nenhuma credencial necessária."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

import labs


class LabTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.report = Path(temp.name) / "teste.txt"
        self.calls = []
        self.corrupt = self.deny = self.open_bucket = False

    def api(self, service, action, *args):
        self.calls.append(action)
        if action == "get-caller-identity":
            return {"Arn": "arn:aws:sts::000000000000:assumed-role/test/lab", "Account": "teste"}
        if action == "get-public-access-block":
            flags = ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")
            return {"PublicAccessBlockConfiguration": dict.fromkeys(flags, not self.open_bucket)}
        if action == "put-object":
            self.data = Path(args[-3]).read_bytes()
        if action == "head-object":
            return {"ContentLength": len(self.data), "ServerSideEncryption": "AES256"}
        if action == "get-object":
            Path(args[-1]).write_bytes(b"erro" if self.corrupt else self.data)
        if action == "describe-subnets":
            return {"Subnets": [{"VpcId": "v", "SubnetId": "s", "AvailableIpAddressCount": 2}]}
        if action == "describe-images":
            return {"Images": [{"CreationDate": "1", "ImageId": "a", "Name": "teste", "RootDeviceName": "/dev/test"}]}
        if action == "create-security-group":
            return {"GroupId": "g"}
        if action == "authorize-security-group-ingress":
            self.assertEqual(args[-1], "8.8.8.8/32")
        if action == "run-instances":
            if self.deny:
                raise RuntimeError("EC2 negado")
            return {"Instances": [{"InstanceId": "i"}]}
        if action == "describe-instances":
            return {"Reservations": [{"Instances": [{"PublicIpAddress": "8.8.4.4"}]}]}
        return {}

    def simulate(self, response=None):
        result = SimpleNamespace(returncode=0, stdout=response or "<code>" + labs.TAG + "</code>\n200")
        def curl(argv, **kwargs):
            if argv[-1].endswith("/ausente.html"):
                return SimpleNamespace(returncode=0, stdout="ausente\n404")
            return result

        with contextlib.ExitStack() as ctx:
            for key, value in [("labs.REPORT", self.report), ("labs.aws", self.api),
                               ("builtins.input", lambda _: "EDN"),
                               ("labs.sys.argv", ["labs.py", "--regiao", "us-west-2"]),
                               ("labs.subprocess.check_output", lambda *a, **k: "8.8.8.8"),
                               ("labs.subprocess.run", curl),
                               ("labs.time.sleep", lambda _: None)]:
                ctx.enter_context(patch(key, value))
            ctx.enter_context(contextlib.redirect_stdout(io.StringIO()))
            return labs.main()

    def test_ok(self):
        self.assertEqual(self.simulate(), 0)
        summary = self.report.read_text(encoding="utf-8")
        self.assertIn("Alteração local detectada", summary)
        self.assertIn("GET /ausente.html | HTTP 404", summary)
        self.assertIn("GET /index.html | HTTP 200", summary)
        self.assertEqual(self.calls[-5:], ["terminate-instances", "wait", "delete-security-group",
                                           "delete-object", "delete-bucket"])

    def test_seguranca(self):
        self.open_bucket = True
        self.assertEqual(self.simulate(), 1)
        self.assertNotIn("put-object", self.calls)
        self.assertIn("delete-bucket", self.calls)

    def test_integridade(self):
        self.corrupt = True
        self.assertEqual(self.simulate(), 1)
        self.assertIn("difere", self.report.read_text(encoding="utf-8"))

    def test_acesso_negado(self):
        self.deny = True
        self.assertEqual(self.simulate(), 1)
        self.assertNotIn("terminate-instances", self.calls)
        self.assertIn("delete-security-group", self.calls)

    def test_pagina_errada(self):
        self.assertEqual(self.simulate("outra página\n200"), 1)
        self.assertIn("terminate-instances", self.calls)


if __name__ == "__main__":
    unittest.main()
