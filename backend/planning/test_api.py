from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from accounts.models import AccountState
from .models import Wedding, Membership, Person, PlanningItem
from tempfile import TemporaryDirectory


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class PlanningApiTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username="owner",password="secret-1234")
        AccountState.objects.create(user=self.user,must_change_password=False)
        self.client=APIClient()
        self.client.force_authenticate(self.user)
        reply=self.client.post("/api/weddings/",{
            "name":"Example wedding","partner1":"Alex","partner2":"Jordan",
            "wedding_types":["Ceremony & reception","Multi-day"],"events":["Ceremony","Reception"],
            "templates":"scratch",
        },format="json")
        self.assertEqual(reply.status_code,201,reply.data)
        self.wid=reply.data["id"]
        self.base=f"/api/weddings/{self.wid}/"

    def test_wedding_task_and_dashboard(self):
        people=self.client.get(self.base+"people/").data
        events=self.client.get(self.base+"events/").data
        self.assertEqual(len(people),2)
        self.assertEqual(len(events),2)
        r=self.client.post(self.base+"tasks/",{"name":"Send invitations","status":"in_progress",
            "people":[p["id"] for p in people],"events":[e["id"] for e in events]},format="json")
        self.assertEqual(r.status_code,201,r.data)
        self.assertEqual(self.client.get(self.base+"dashboard/").data["tasks"],
            {"in_progress":1,"remaining":1,"complete":0})
        result=self.client.patch(self.base+"tasks/"+r.data["id"]+"/",{"status":"complete"},format="json")
        self.assertEqual(result.status_code,200)
        self.assertEqual(self.client.get(self.base+"dashboard/").data["tasks"]["complete"],1)

    def test_cross_workspace_denied(self):
        other=Wedding.objects.create(name="Other")
        foreign=Person.objects.create(wedding=other,preferred_name="Person")
        result=self.client.post(self.base+"tasks/",{"name":"Bad","people":[str(foreign.id)]},format="json")
        self.assertEqual(result.status_code,400)
        self.assertEqual(self.client.get(f"/api/weddings/{other.id}/tasks/").status_code,404)
        self.assertEqual(len(self.client.get(self.base+"tasks/").data),0)

    def test_layout_persistence(self):
        layout=[{"id":"tasks","wide":True},{"id":"rsvps","wide":False}]
        r=self.client.patch(self.base+"dashboard/",{"layout":layout},format="json")
        self.assertEqual(r.status_code,200,r.data)
        self.assertEqual(self.client.get(self.base+"dashboard/").data["layout"],layout)

    def test_guest_groups_and_manual_rsvp(self):
        invalid=self.client.post(self.base+"invitation-group/",{"names":["One","Two"],"kind":"household","plus_one":True},format="json")
        self.assertEqual(invalid.status_code,400)
        group=self.client.post(self.base+"invitation-group/",{"names":["One","Two","Three"],"kind":"household"},format="json")
        self.assertEqual(group.status_code,201,group.data)
        self.assertEqual(len(group.data["people"]),3)
        e=self.client.get(self.base+"events/").data[0]
        response=self.client.post(self.base+"rsvps/",{"person":group.data["people"][0],"event":e["id"],"status":"yes","meal":"Vegetarian"},format="json")
        self.assertEqual(response.status_code,200,response.data)
        self.assertEqual(self.client.get(self.base+"dashboard/").data["rsvps"]["yes"],1)

    def test_seating_duplicate_assignment(self):
        p=self.client.get(self.base+"people/").data[0]["id"]
        table={"id":"t1","label":"A","shape":"circle","capacity":2,"x":10,"y":10,"assigned":[p]}
        bad=self.client.post(self.base+"records/seating/",{"name":"Plan","details":{"width":50,"length":50,"tables":[table,{**table,"id":"t2"}]}},format="json")
        self.assertEqual(bad.status_code,400,bad.data)
        good=self.client.post(self.base+"records/seating/",{"name":"Plan","details":{"width":50,"length":50,"tables":[table]}},format="json")
        self.assertEqual(good.status_code,201,good.data)

    def test_private_documents_and_download(self):
        with TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder):
            r=self.client.post(self.base+"records/documents/",{"name":"Private file","visibility":"private"},format="json")
            self.assertEqual(r.status_code,201,r.data)
            path=self.base+"records/documents/"+r.data["id"]+"/"
            upload=self.client.post(path+"upload/",{"file":SimpleUploadedFile("test.txt",b"private")},format="multipart")
            self.assertEqual(upload.status_code,201,upload.data)
            file_path=path+"files/"+upload.data["id"]+"/"
            self.assertEqual(b"".join(self.client.get(file_path).streaming_content),b"private")
            other=get_user_model().objects.create_user(username="collaborator")
            AccountState.objects.create(user=other,must_change_password=False)
            Membership.objects.create(wedding_id=self.wid,user=other,module_permissions={"documents":"view"})
            self.client.force_authenticate(other)
            self.assertEqual(self.client.get(self.base+"records/documents/").data,[])
            self.assertEqual(self.client.get(file_path).status_code,404)
            self.assertEqual(self.client.post(self.base+"records/documents/",{"name":"Bad"},format="json").status_code,403)

    def test_event_ics(self):
        event=self.client.get(self.base+"events/").data[0]
        self.client.patch(self.base+"events/"+event["id"]+"/",{"starts_at":"2027-06-19T15:00:00Z"},format="json")
        r=self.client.get(self.base+"events/"+event["id"]+"/ics/")
        self.assertEqual(r.status_code,200)
        self.assertIn(b"BEGIN:VCALENDAR",r.content)
