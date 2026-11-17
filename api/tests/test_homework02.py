"""Проверки задания к практике 2. Запуск: python -m unittest discover -s tests -v"""
import unittest
from fastapi.testclient import TestClient
from app.main import app
from app import storage


class Homework02Tests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.original_clubs = {k: v.copy() for k, v in storage.CLUBS.items()}
        self.original_events = {k: v.copy() for k, v in storage.EVENTS.items()}

    def tearDown(self):
        storage.CLUBS.clear()
        storage.CLUBS.update(self.original_clubs)
        storage.EVENTS.clear()
        storage.EVENTS.update(self.original_events)

    def test_create_and_trim(self):
        r = self.client.post('/api/clubs', json={'name': '  Настольные игры  '})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()['name'], 'Настольные игры')
        self.assertIsInstance(r.json()['id'], int)

    def test_create_duplicate_ignores_case(self):
        r = self.client.post('/api/clubs', json={'name': 'it-КЛУБ'})
        self.assertEqual(r.status_code, 409)

    def test_invalid_names(self):
        for name in ('', '  ', ' А ', 'x' * 101):
            with self.subTest(name=name):
                r = self.client.post('/api/clubs', json={'name': name})
                self.assertEqual(r.status_code, 422)

    def test_patch(self):
        r = self.client.patch('/api/clubs/3', json={'name': '  Вечерний киноКЛУБ  '})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['name'], 'Вечерний киноКЛУБ')
        self.assertEqual(self.client.patch('/api/clubs/3', json={'name': 'IT-КЛУБ'}).status_code, 409)
        self.assertEqual(self.client.patch('/api/clubs/999', json={'name': 'Новый'}).status_code, 404)

    def test_delete_referenced_club(self):
        r = self.client.delete('/api/clubs/1')
        self.assertEqual(r.status_code, 409)
        self.assertIn('1', r.json()['detail'])

    def test_delete_free_club(self):
        r = self.client.delete('/api/clubs/3')
        self.assertEqual(r.status_code, 204)
        self.assertEqual(self.client.get('/api/clubs/3').status_code, 404)
        self.assertEqual(self.client.delete('/api/clubs/999').status_code, 404)

    def test_events_filters(self):
        r = self.client.get('/api/events', params={'room_id': 2, 'q': 'ШАХМАТ'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['total'], 1)
        self.assertEqual(r.json()['items'][0]['id'], 2)
        self.assertEqual(self.client.get('/api/events', params={'room_id': 1, 'q': 'шахмат'}).json()['total'], 0)

    def test_events_filter_and_pagination(self):
        r = self.client.get('/api/events', params={'room_id': 2, 'q': 'турнир', 'page': 2, 'size': 1})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['total'], 1)
        self.assertEqual(r.json()['items'], [])

    def test_query_constraints(self):
        self.assertEqual(self.client.get('/api/events?q=a').status_code, 422)
        self.assertEqual(self.client.get('/api/events', params={'q': 'x' * 51}).status_code, 422)

    def test_swagger(self):
        r = self.client.get('/openapi.json')
        self.assertEqual(r.status_code, 200)
        paths = r.json()['paths']
        for path, method in [('/api/clubs', 'post'), ('/api/clubs/{club_id}', 'patch'), ('/api/clubs/{club_id}', 'delete')]:
            op = paths[path][method]
            self.assertTrue(op.get('summary'))
            self.assertTrue(op.get('description'))
            self.assertIn('422', op['responses'])
        self.assertIn('q', {p['name'] for p in paths['/api/events']['get']['parameters']})
        self.assertIn('room_id', {p['name'] for p in paths['/api/events']['get']['parameters']})


if __name__ == '__main__':
    unittest.main()
