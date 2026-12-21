import os
import tempfile
import unittest

from payflow.domain import TransactionStatus
from payflow.infrastructure import InMemoryTransactionRepository, JsonFileTransactionRepository
from tests.helpers import make_service, req


class RepositoryContract:
    """The same tests run against every repository implementation (Liskov)."""

    def make_repo(self):
        raise NotImplementedError

    def test_save_get_update(self):
        service = make_service(self.make_repo())
        tx = service.authorize(req())
        service.capture(tx.id)
        service.refund(tx.id, "25.00")
        loaded = service.get(tx.id)
        self.assertEqual(loaded.status, TransactionStatus.PARTIALLY_REFUNDED)
        self.assertEqual(loaded.refunded_amount.amount_minor, 2500)
        self.assertEqual(len(loaded.events), 3)

    def test_missing(self):
        self.assertIsNone(self.make_repo().get("txn_nope"))

    def test_changes_need_save(self):
        repo = self.make_repo()
        service = make_service(repo)
        tx = service.authorize(req())
        tx.capture()  # changed in memory only, not saved
        self.assertEqual(repo.get(tx.id).status, TransactionStatus.AUTHORIZED)


class InMemoryRepositoryTests(RepositoryContract, unittest.TestCase):
    def make_repo(self):
        return InMemoryTransactionRepository()


class JsonRepositoryTests(RepositoryContract, unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "tx.json")

    def tearDown(self):
        self.dir.cleanup()

    def make_repo(self):
        return JsonFileTransactionRepository(self.path)

    def test_data_survives_restart(self):
        tx = make_service(self.make_repo()).authorize(req())
        reloaded = make_service(JsonFileTransactionRepository(self.path)).get(tx.id)
        self.assertEqual(reloaded.id, tx.id)
        self.assertEqual(reloaded.card.token, tx.card.token)

    def test_file_never_contains_card_number(self):
        make_service(self.make_repo()).authorize(req(cvv="987"))
        with open(self.path) as f:
            content = f.read()
        self.assertNotIn("4111111111111111", content)
        self.assertNotIn('"987"', content)
        self.assertNotIn("cvv", content.lower())


if __name__ == "__main__":
    unittest.main()
