from datetime import datetime

from django.test import SimpleTestCase

from planner.serializers import TripRequestSerializer


class ApiDocsTests(SimpleTestCase):
    def test_backend_address_opens_the_api_page(self):
        response = self.client.get("/", follow=True)
        self.assertEqual(response.redirect_chain, [("/docs/", 302)])
        self.assertContains(response, "Truck Weather Routing API")

    def test_schema_lists_both_endpoints(self):
        schema = self.client.get("/api/schema/?format=json").json()
        self.assertEqual(set(schema["paths"]), {"/api/places/", "/api/routes/plan/"})

    def test_example_trip_can_be_sent_as_it_is(self):
        schema = self.client.get("/api/schema/?format=json").json()
        body = schema["paths"]["/api/routes/plan/"]["post"]["requestBody"]
        [example] = body["content"]["application/json"]["examples"].values()
        self.assertTrue(TripRequestSerializer(data=example["value"]).is_valid())
        self.assertGreater(datetime.fromisoformat(example["value"]["departure"]), datetime.now())
