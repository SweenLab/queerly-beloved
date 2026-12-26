"""Shared planning entities. Every planning record belongs to one wedding."""
import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Record(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Wedding(Record):
    name = models.CharField(max_length=200)
    main_date = models.DateField(null=True, blank=True)
    timezone = models.CharField(max_length=64, default="UTC")
    currency = models.CharField(max_length=3, default="USD")
    wedding_types = models.JSONField(default=list, blank=True)
    # Module preferences hide sections without deleting data.
    module_preferences = models.JSONField(default=dict, blank=True)
    planning_preferences = models.JSONField(default=dict, blank=True)


class WeddingRecord(Record):
    wedding = models.ForeignKey(Wedding, on_delete=models.CASCADE)

    class Meta:
        abstract = True


class Person(WeddingRecord):
    preferred_name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    pronouns = models.CharField(max_length=80, blank=True)
    notes = models.TextField(blank=True)
    # A participant need not have an application account.


class PersonRole(WeddingRecord):
    class Kind(models.TextChoices):
        PARTNER = "partner", "Partner"
        PARTY = "party", "Wedding party"
        GUEST = "guest", "Guest"
        COLLABORATOR = "collaborator", "Collaborator"
        OTHER = "other", "Other"

    person = models.ForeignKey(Person, on_delete=models.CASCADE, related_name="roles")
    kind = models.CharField(max_length=20, choices=Kind.choices)
    title = models.CharField(max_length=100, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["person", "kind", "title"], name="unique_person_role"),
        ]

    def clean(self):
        super().clean()
        if self.person_id and self.person.wedding_id != self.wedding_id:
            raise ValidationError({"person": "Person belongs to a different wedding."})


class Membership(WeddingRecord):
    class Role(models.TextChoices):
        OWNER = "owner", "Owner"
        COLLABORATOR = "collaborator", "Collaborator"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    person = models.ForeignKey(Person, on_delete=models.SET_NULL, null=True, blank=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.COLLABORATOR)
    module_permissions = models.JSONField(default=dict, blank=True)
    dashboard_layout = models.JSONField(default=list, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["wedding", "user"], name="unique_wedding_member"),
        ]

    def clean(self):
        super().clean()
        if self.person_id and self.person.wedding_id != self.wedding_id:
            raise ValidationError({"person": "Person belongs to a different wedding."})


class Event(WeddingRecord):
    class Kind(models.TextChoices):
        WEDDING = "wedding", "Wedding event"
        APPOINTMENT = "appointment", "Planning appointment"

    class Status(models.TextChoices):
        UNDECIDED = "undecided", "Undecided"
        TENTATIVE = "tentative", "Tentative"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    name = models.CharField(max_length=200)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.WEDDING)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.UNDECIDED)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    all_day = models.BooleanField(default=False)
    location = models.CharField(max_length=300, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(ends_at__isnull=True) | Q(starts_at__isnull=True) | Q(ends_at__gte=models.F("starts_at")),
                name="event_end_not_before_start",
            ),
        ]


class Task(WeddingRecord):
    class Status(models.TextChoices):
        NOT_STARTED = "not_started", "Not started"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETE = "complete", "Complete"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        NORMAL = "normal", "Normal"
        HIGH = "high", "High"

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOT_STARTED)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.NORMAL)
    deadline = models.DateField(null=True, blank=True)
    events = models.ManyToManyField(Event, through="TaskEvent", blank=True)
    assignees = models.ManyToManyField(Person, through="TaskAssignee", blank=True)

    @classmethod
    def counts_for(cls, wedding):
        tasks = cls.objects.filter(wedding=wedding)
        return tasks.aggregate(
            in_progress=models.Count("pk", filter=Q(status=cls.Status.IN_PROGRESS)),
            remaining=models.Count("pk", filter=~Q(status=cls.Status.COMPLETE)),
            complete=models.Count("pk", filter=Q(status=cls.Status.COMPLETE)),
        )


class TaskEvent(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["task", "event"], name="unique_task_event"),
        ]

    def clean(self):
        super().clean()
        if self.task_id and self.event_id and self.task.wedding_id != self.event.wedding_id:
            raise ValidationError({"event": "Event belongs to a different wedding."})


class TaskAssignee(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE)
    person = models.ForeignKey(Person, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["task", "person"], name="unique_task_assignee"),
        ]

    def clean(self):
        super().clean()
        if self.task_id and self.person_id and self.task.wedding_id != self.person.wedding_id:
            raise ValidationError({"person": "Person belongs to a different wedding."})

class PlanningItem(WeddingRecord):
    module = models.CharField(max_length=40, db_index=True)
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=100, blank=True)
    deadline = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    details = models.JSONField(default=dict, blank=True)
    visibility = models.CharField(max_length=10, default="all")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    allowed_users = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name="shared_planning_items")
    people = models.ManyToManyField(Person, blank=True)
    events = models.ManyToManyField(Event, blank=True)

    class Meta:
        indexes = [models.Index(fields=["wedding", "module"])]


def attachment_path(instance, filename):
    return f"{instance.record.wedding_id}/{uuid.uuid4().hex}"


class Attachment(Record):
    record = models.ForeignKey(PlanningItem, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(upload_to=attachment_path)
    original_name = models.CharField(max_length=255)
    size = models.PositiveBigIntegerField()


class GuestResponse(WeddingRecord):
    person = models.ForeignKey(Person, on_delete=models.PROTECT)
    event = models.ForeignKey(Event, on_delete=models.PROTECT)
    status = models.CharField(max_length=12, default="pending")
    meal = models.CharField(max_length=200, blank=True)
    dietary = models.CharField(max_length=500, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["person","event"],name="unique_guest_event_response")]
