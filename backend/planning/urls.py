from django.urls import path
from . import api
urlpatterns=[
    path("weddings/",api.weddings),
    path("weddings/<uuid:wid>/",api.wedding_detail),
    path("weddings/<uuid:wid>/collaborators/",api.collaborators),
    path("weddings/<uuid:wid>/collaborators/<uuid:mid>/",api.remove_collaborator),
    path("weddings/<uuid:wid>/people/",api.people),
    path("weddings/<uuid:wid>/people/<uuid:pid>/",api.person_detail),
    path("weddings/<uuid:wid>/events/",api.events),
    path("weddings/<uuid:wid>/events/<uuid:eid>/",api.event_detail),
    path("weddings/<uuid:wid>/events/<uuid:eid>/ics/",api.ical),
    path("weddings/<uuid:wid>/tasks/",api.tasks),
    path("weddings/<uuid:wid>/tasks/<uuid:tid>/",api.task_detail),
    path("weddings/<uuid:wid>/rsvps/",api.rsvps),
    path("weddings/<uuid:wid>/invitation-group/",api.invitation_group),
    path("weddings/<uuid:wid>/dashboard/",api.dashboard),
    path("weddings/<uuid:wid>/records/<str:module>/",api.records),
    path("weddings/<uuid:wid>/records/<str:module>/<uuid:rid>/",api.record_detail),
    path("weddings/<uuid:wid>/records/<str:module>/<uuid:rid>/upload/",api.upload),
    path("weddings/<uuid:wid>/records/<str:module>/<uuid:rid>/files/<uuid:aid>/",api.attachment),
]
