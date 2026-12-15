"""Invariantes dos componentes internos da versão corrigida."""

import unittest
from unittest.mock import patch
from uuid import uuid4

from assistant import cache, content_policy, db, knowledge, main, schemas


class DesignChecks(unittest.TestCase):
    def test_cache_includes_tenant_predicate(self):
        with patch.object(db, "connect") as connect:
            connection = connect.return_value.__enter__.return_value
            connection.execute.return_value.fetchone.return_value = None
            cache.get_exact("tenant-a", "Qual é a política interna?")
            sql, params = connection.execute.call_args.args
            self.assertIn("WHERE tenant_id = %s", sql)
            self.assertEqual(params[0], "tenant-a")

            cache.get_semantic("tenant-b", [1.0] * 256)
            sql, params = connection.execute.call_args.args
            self.assertIn("WHERE tenant_id = %s", sql)
            self.assertEqual(params[1], "tenant-b")

    def test_personal_flow_uses_current_hr_and_skips_cache(self):
        employee = {"name": "Pessoa de teste", "cpf": "", "salary": "",
                    "vacation_days": 12, "benefits": []}
        with (
            patch.object(main.hr, "get_employee", return_value=employee) as get_employee,
            patch.object(main.llm, "embed", return_value=[[0.0] * 256]),
            patch.object(main.retrieval, "search", return_value=[]),
            patch.object(main.llm, "chat", return_value=('{"answer":"Saldo: 12 dias.","sources":[]}', {})),
            patch.object(cache, "get_exact") as get_exact,
            patch.object(cache, "get_semantic") as get_semantic,
            patch.object(cache, "put") as put,
        ):
            response = main.ask(schemas.AskRequest(question="Qual é meu saldo de férias?"), "tenant-a", "E100")
        get_employee.assert_called_once_with("tenant-a", "E100")
        get_exact.assert_not_called()
        get_semantic.assert_not_called()
        put.assert_not_called()
        self.assertEqual(response["origin"], "model")

    def test_index_contains_only_current_document_version(self):
        tenant_id = f"test-{uuid4().hex}"
        title = "Horário de atendimento"
        def chunks():
            with db.connect() as conn:
                return conn.execute(
                    "SELECT content FROM chunks WHERE tenant_id = %s ORDER BY ordinal",
                    (tenant_id,),
                ).fetchall()

        try:
            knowledge.upsert_document(tenant_id, "horario", title, "O atendimento começa às 08h.")
            self.assertIn("08h", chunks()[0][0])
            summary = knowledge.upsert_document(tenant_id, "horario", title, "O atendimento começa às 09h.")
            self.assertEqual(summary["indexed"], ["horario"])
            self.assertEqual(len(chunks()), 1)
            self.assertIn("09h", chunks()[0][0])
            summary = knowledge.upsert_document(tenant_id, "horario", title, "O atendimento começa às 09h.")
            self.assertEqual(summary["unchanged"], ["horario"])
            knowledge.delete_document(tenant_id, "horario")
            self.assertEqual(chunks(), [])
        finally:
            knowledge.delete_document(tenant_id, "horario")

    def test_publication_accepts_ordinary_policy(self):
        text = "Envie o pedido de férias para rh@example.test. Guarde sua senha em um lugar seguro."
        self.assertFalse(content_policy.rejected(text.replace(". Guarde", ".\n\nGuarde")))

    def test_malformed_model_output_fails_closed(self):
        self.assertEqual(main.parse_model_output('{"answer":null}'), (main.SAFE_ANSWER, []))


if __name__ == "__main__":
    unittest.main()
