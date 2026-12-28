import os
import unittest
from server import DEMO
from rag import Index, answer, chunks


class Retrieval(unittest.TestCase):
    def setUp(self):
        self.idx=Index(':memory:',os.getenv('TEST_DSN'))
        self.addCleanup(self.idx.db.close)
        for name,body in DEMO.items():
            self.idx.add(name,body.encode())

    def test_examples(self):
        for i,q in enumerate(('payment retry','temporary admin access','duplicate Kafka events')):
            self.assertEqual(self.idx.search(q)[0]['name'],list(DEMO)[i])

    def test_no_context(self):
        self.assertEqual(answer(self.idx,'planetary biology',self.fail)['mode'],'empty')

    def test_fail_closed(self):
        for value in ('invalid','{}','{"answer":"ok","citations":[999]}','{"answer":"ok","citations":[true]}'):
            self.assertFalse(answer(self.idx,'payment retry',lambda p:value)['answer'])

    def test_cited(self):
        result=answer(self.idx,'gateway timeout',lambda p:'{"answer":"Check status.","citations":[1]}')
        self.assertEqual(result['mode'],'draft')

    def test_chunking(self):
        self.assertGreater(len(chunks('a.md',b'token '*170)),1)
        for name,data in [('a.txt',b''),('a.py',b'no'),('a.txt',b'x'*2000001)]:
            with self.assertRaises(ValueError):chunks(name,data)

    def test_upload_and_remove(self):
        raw='Проверка лимита перевода'.encode()
        self.assertTrue(self.idx.add('test.txt',raw))
        self.assertFalse(self.idx.add('other.md',raw))
        self.idx.delete(self.idx.search('лимита')[0]['doc'])
        self.assertFalse(self.idx.search('лимита'))
