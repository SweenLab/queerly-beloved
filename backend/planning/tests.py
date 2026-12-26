from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from .models import Wedding, Person, PersonRole, Membership, Event, Task, TaskEvent, TaskAssignee


class FoundationTests(TestCase):
    def setUp(self):
        self.wedding = Wedding.objects.create(name="Our wedding")
        self.other_wedding = Wedding.objects.create(name="Another wedding")

    def test_person_can_have_multiple_roles_without_account(self):
        person = Person.objects.create(wedding=self.wedding, preferred_name="Example")
        PersonRole.objects.create(wedding=self.wedding, person=person, kind=PersonRole.Kind.GUEST)
        PersonRole.objects.create(wedding=self.wedding, person=person, kind=PersonRole.Kind.PARTY)
        self.assertEqual(person.roles.count(), 2)
        self.assertFalse(Membership.objects.filter(person=person).exists())

    def test_dashboard_counts_are_isolated(self):
        Task.objects.create(wedding=self.wedding, name="A")
        Task.objects.create(wedding=self.wedding, name="B", status=Task.Status.IN_PROGRESS)
        Task.objects.create(wedding=self.wedding, name="C", status=Task.Status.COMPLETE)
        Task.objects.create(wedding=self.other_wedding, name="Other")
        self.assertEqual(Task.counts_for(self.wedding), {
            "in_progress": 1, "remaining": 2, "complete": 1,
        })

    def test_cross_wedding_event_link_validation(self):
        task = Task.objects.create(wedding=self.wedding, name="A")
        event = Event.objects.create(wedding=self.other_wedding, name="Other")
        with self.assertRaises(ValidationError):
            TaskEvent(task=task, event=event).full_clean()

    def test_cross_wedding_assignee_validation(self):
        task = Task.objects.create(wedding=self.wedding, name="A")
        person = Person.objects.create(wedding=self.other_wedding, preferred_name="Other")
        with self.assertRaises(ValidationError):
            TaskAssignee(task=task, person=person).full_clean()

    def test_cross_wedding_role_validation(self):
        person = Person.objects.create(wedding=self.other_wedding, preferred_name="Other")
        with self.assertRaises(ValidationError):
            PersonRole(wedding=self.wedding, person=person, kind=PersonRole.Kind.GUEST).full_clean()

    def test_cross_wedding_membership_validation(self):
        person = Person.objects.create(wedding=self.other_wedding, preferred_name="Other")
        user = get_user_model().objects.create_user(username="example")
        with self.assertRaises(ValidationError):
            Membership(wedding=self.wedding, person=person, user=user).full_clean()

    def test_health(self):
        self.assertEqual(self.client.get("/api/health/").json(), {"status": "ok"})
