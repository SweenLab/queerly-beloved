from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from uuid import UUID
from pathlib import Path
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, PermissionDenied
from .catalog import MODULES, RECORD_MODULES, WIDGETS, default_layout
from .models import Wedding, Membership, Person, PersonRole, Event, Task, TaskEvent, TaskAssignee, PlanningItem, Attachment, GuestResponse


def fail(message):
    raise ValidationError({"error": message})


def data_dict(request):
    if not isinstance(request.data, dict):
        fail("Expected an object.")
    return request.data


def text(data, key, maxlen=200, default=""):
    value = data.get(key, default)
    if not isinstance(value, str) or len(value) > maxlen:
        fail("Invalid " + key)
    return value.strip()


def day(value):
    if value in ("", None):
        return None
    try:
        result = parse_date(value)
        if result is None: raise ValueError
        return result
    except (ValueError, TypeError):
        fail("Invalid date.")


def instant(value):
    if value in ("", None):
        return None
    try:
        result = parse_datetime(value)
        if result is None: raise ValueError
        if timezone.is_naive(result): result = timezone.make_aware(result)
        return result
    except (ValueError, TypeError):
        fail("Invalid date/time.")


def ids(value):
    if not isinstance(value, list):
        fail("Expected a list of identifiers.")
    try:
        return list(dict.fromkeys(UUID(str(x)) for x in value))
    except (ValueError, TypeError):
        fail("Invalid identifier.")


def scoped_links(model, wedding, values):
    wanted = ids(values)
    found = list(model.objects.filter(wedding=wedding, pk__in=wanted))
    if len(found) != len(wanted):
        fail("A linked record does not belong to this wedding.")
    return found


def membership(request, wid, module=None, edit=False):
    m = get_object_or_404(Membership, wedding_id=wid, user=request.user)
    if m.role != Membership.Role.OWNER and module:
        level = m.module_permissions.get(module, "none")
        if level not in (("edit",) if edit else ("view", "edit")):
            raise PermissionDenied("You do not have access to this module.")
    return m


def is_owner(m):
    return m.role == Membership.Role.OWNER


def require_owner(m):
    if not is_owner(m):
        raise PermissionDenied("Wedding owner access required.")


def wedding_json(m):
    w = m.wedding
    return {"id": str(w.id), "name": w.name, "main_date": w.main_date,
            "timezone": w.timezone, "currency": w.currency, "wedding_types": w.wedding_types,
            "module_preferences": w.module_preferences, "planning_preferences": w.planning_preferences,
            "role": m.role, "module_permissions": m.module_permissions, "dashboard_layout": m.dashboard_layout}


@api_view(["GET", "POST"])
@transaction.atomic
def weddings(request):
    if request.method == "GET":
        return Response([wedding_json(m) for m in Membership.objects.filter(user=request.user).select_related("wedding")])
    d = data_dict(request)
    name = text(d, "name")
    if not name: fail("A wedding name is required.")
    types = d.get("wedding_types", [])
    modules = d.get("modules", list(MODULES))
    if not isinstance(types, list) or not all(isinstance(x, str) and len(x) <= 100 for x in types):
        fail("Invalid wedding types.")
    if not isinstance(modules, list) or not all(x in MODULES for x in modules):
        fail("Invalid modules.")
    currency = text(d, "currency", 3, "USD").upper()
    if len(currency) != 3 or not currency.isalpha(): fail("Currency must be a three-letter code.")
    tz = text(d, "timezone", 64, "UTC")
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    try: ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError): fail("Invalid timezone.")
    prefs = d.get("planning_preferences", {})
    if not isinstance(prefs, dict): fail("Invalid planning preferences.")
    w = Wedding.objects.create(name=name, main_date=day(d.get("main_date")),
        timezone=tz, currency=currency, wedding_types=list(dict.fromkeys(types)),
        module_preferences={x: x in modules for x in MODULES}, planning_preferences=prefs)
    m = Membership.objects.create(wedding=w, user=request.user, role=Membership.Role.OWNER,
                                  dashboard_layout=default_layout())
    for key in ("partner1", "partner2"):
        name = text(d, key)
        if name:
            p = Person.objects.create(wedding=w, preferred_name=name)
            PersonRole.objects.create(wedding=w, person=p, kind=PersonRole.Kind.PARTNER)
    events = d.get("events", [])
    if not isinstance(events, list) or not all(isinstance(x, str) and 0 < len(x) <= 200 for x in events):
        fail("Invalid event names.")
    for name in dict.fromkeys(events):
        Event.objects.create(wedding=w, name=name)
    if d.get("templates") != "scratch":
        for name in ("Set a wedding budget", "Research venues", "Build guest list", "Research vendors",
                     "Choose wedding colors", "Prepare invitations", "Confirm ceremony details"):
            Task.objects.create(wedding=w, name=name, category="Planning")
    return Response(wedding_json(m), status=201)


@api_view(["GET", "PATCH"])
def wedding_detail(request, wid):
    m = membership(request, wid)
    if request.method == "PATCH":
        require_owner(m)
        d = data_dict(request); w = m.wedding
        if "name" in d:
            w.name = text(d, "name")
            if not w.name: fail("Wedding name required.")
        if "main_date" in d: w.main_date = day(d["main_date"])
        if "modules" in d:
            modules = d["modules"]
            if not isinstance(modules, list) or not all(x in MODULES for x in modules): fail("Invalid modules.")
            w.module_preferences = {x: x in modules for x in MODULES}
        if "planning_preferences" in d:
            if not isinstance(d["planning_preferences"], dict): fail("Invalid preferences.")
            w.planning_preferences = d["planning_preferences"]
        w.save()
    return Response(wedding_json(m))


@api_view(["GET", "POST"])
@transaction.atomic
def collaborators(request, wid):
    m = membership(request,wid); require_owner(m)
    if request.method=="POST":
        from django.contrib.auth import get_user_model
        from accounts.services import normalize_username
        d=data_dict(request)
        try: username=normalize_username(d.get("username"))
        except ValueError as e: fail(str(e))
        user=get_object_or_404(get_user_model(),username=username,is_active=True)
        permissions=d.get("permissions",{})
        if not isinstance(permissions,dict) or any(k not in MODULES or v not in ("none","view","edit") for k,v in permissions.items()):
            fail("Invalid permissions.")
        member,created=Membership.objects.get_or_create(wedding=m.wedding,user=user,
                       defaults={"dashboard_layout":default_layout()})
        if member.role==Membership.Role.OWNER: fail("Cannot change an owner through collaborator settings.")
        member.module_permissions=permissions
        if "person" in d:
            member.person=get_object_or_404(Person,wedding=m.wedding,pk=d["person"]) if d["person"] else None
        member.save()
    return Response([{"id":str(x.id),"username":x.user.username,"role":x.role,
                      "permissions":x.module_permissions,"person":str(x.person_id) if x.person_id else ""} for x in Membership.objects.filter(wedding=m.wedding).select_related("user")])


@api_view(["DELETE"])
def remove_collaborator(request,wid,mid):
    m=membership(request,wid); require_owner(m)
    target=get_object_or_404(Membership,wedding=m.wedding,pk=mid,role=Membership.Role.COLLABORATOR)
    target.delete()
    return Response(status=204)


def person_json(p):
    return {"id":str(p.id),"name":p.preferred_name,"email":p.email,"phone":p.phone,
            "pronouns":p.pronouns,"notes":p.notes,
            "roles":[{"kind":r.kind,"title":r.title} for r in p.roles.all()]}


@api_view(["GET","POST"])
@transaction.atomic
def people(request,wid):
    m=membership(request,wid)
    if request.method=="GET":
        # Only name and role for members without guest or party module permission.
        full=is_owner(m) or any(m.module_permissions.get(k) in ("view","edit") for k in ("guests","party"))
        people=Person.objects.filter(wedding=m.wedding).prefetch_related("roles").order_by("preferred_name")
        return Response([person_json(p) if full else {"id":str(p.id),"name":p.preferred_name,
                           "roles":[{"kind":r.kind,"title":r.title} for r in p.roles.all()]} for p in people])
    d=data_dict(request)
    kind=d.get("role","guest")
    if kind not in PersonRole.Kind.values: fail("Invalid role.")
    membership(request,wid,"party" if kind=="party" else "guests", True)
    p=create_person(m.wedding,d,kind)
    return Response(person_json(p),status=201)


def create_person(w,d,kind="guest"):
    name=text(d,"name")
    if not name: fail("Name is required.")
    p=Person.objects.create(wedding=w,preferred_name=name,email=text(d,"email",254),
        phone=text(d,"phone",50),pronouns=text(d,"pronouns",80),notes=text(d,"notes",10000))
    PersonRole.objects.create(wedding=w,person=p,kind=kind,title=text(d,"role_title",100))
    return p


@api_view(["PATCH","DELETE"])
@transaction.atomic
def person_detail(request,wid,pid):
    m=membership(request,wid)
    p=get_object_or_404(Person,wedding=m.wedding,pk=pid)
    role_types=set(p.roles.values_list("kind",flat=True))
    if not is_owner(m) and not (role_types and role_types <= {"guest"} and m.module_permissions.get("guests")=="edit"):
        require_owner(m)
    if request.method=="DELETE":
        # Prevent unnoticed loss of data and seating associations.
        if p.task_set.exists() or p.roles.filter(kind="partner").exists() or GuestResponse.objects.filter(person=p).exists() or PlanningItem.objects.filter(wedding=m.wedding,people=p).exists():
            fail("Remove linked assignments and responses before deleting this person.")
        p.delete(); return Response(status=204)
    d=data_dict(request)
    for key,field,maxlen in [("name","preferred_name",200),("email","email",254),("phone","phone",50),("pronouns","pronouns",80),("notes","notes",10000)]:
        if key in d: setattr(p,field,text(d,key,maxlen))
    if not p.preferred_name: fail("Name required.")
    if "role" in d:
        kind=d["role"]
        if kind not in PersonRole.Kind.values: fail("Invalid role.")
        PersonRole.objects.get_or_create(wedding=m.wedding,person=p,kind=kind,title=text(d,"role_title",100))
    p.save(); return Response(person_json(p))


def event_json(e):
    return {"id":str(e.id),"name":e.name,"kind":e.kind,"status":e.status,
            "starts_at":e.starts_at,"ends_at":e.ends_at,"all_day":e.all_day,"location":e.location,"notes":e.notes}


@api_view(["GET","POST"])
def events(request,wid):
    m=membership(request,wid,"events" if request.method=="POST" else None,request.method=="POST")
    if request.method=="GET":
        full = is_owner(m) or any(m.module_permissions.get(x) in ("view","edit") for x in ("events","calendar"))
        return Response([event_json(e) if full else {"id":str(e.id),"name":e.name} for e in Event.objects.filter(wedding=m.wedding).order_by("starts_at","name")])
    d=data_dict(request); e=Event(wedding=m.wedding); save_event(e,d); return Response(event_json(e),status=201)


def save_event(e,d):
    for key in ("name","location","notes"):
        if key in d: setattr(e,key,text(d,key,10000 if key=="notes" else 300))
    if not e.name: fail("Event name required.")
    for key,choices in [("kind",Event.Kind.values),("status",Event.Status.values)]:
        if key in d:
            if d[key] not in choices: fail("Invalid "+key)
            setattr(e,key,d[key])
    for key in ("starts_at","ends_at"):
        if key in d: setattr(e,key,instant(d[key]))
    if e.starts_at and e.ends_at and e.ends_at<e.starts_at: fail("End precedes start.")
    if "all_day" in d: e.all_day=bool(d["all_day"])
    e.save()


@api_view(["PATCH","DELETE"])
def event_detail(request,wid,eid):
    m=membership(request,wid,"events",True)
    e=get_object_or_404(Event,wedding=m.wedding,pk=eid)
    if request.method=="DELETE":
        if e.task_set.exists() or GuestResponse.objects.filter(event=e).exists() or PlanningItem.objects.filter(wedding=m.wedding,events=e).exists():
            fail("Remove linked records before deleting this event.")
        e.delete(); return Response(status=204)
    save_event(e,data_dict(request)); return Response(event_json(e))


def task_json(t):
    return {"id":str(t.id),"name":t.name,"category":t.category,"description":t.description,
            "status":t.status,"priority":t.priority,"deadline":t.deadline,
            "events":[str(x) for x in t.events.values_list("id",flat=True)],
            "people":[str(x) for x in t.assignees.values_list("id",flat=True)]}


@api_view(["GET","POST"])
@transaction.atomic
def tasks(request,wid):
    m=membership(request,wid,"tasks",request.method=="POST")
    if request.method=="GET":
        return Response([task_json(t) for t in Task.objects.filter(wedding=m.wedding).order_by("deadline","created_at")])
    t=Task(wedding=m.wedding); save_task(t,data_dict(request)); return Response(task_json(t),status=201)


def save_task(t,d):
    for key,limit in [("name",200),("category",100),("description",10000)]:
        if key in d: setattr(t,key,text(d,key,limit))
    if not t.name: fail("Task name required.")
    for key,choices in [("status",Task.Status.values),("priority",Task.Priority.values)]:
        if key in d:
            if d[key] not in choices: fail("Invalid "+key)
            setattr(t,key,d[key])
    if "deadline" in d: t.deadline=day(d["deadline"])
    t.save()
    if "events" in d: t.events.set(scoped_links(Event,t.wedding,d["events"]))
    if "people" in d: t.assignees.set(scoped_links(Person,t.wedding,d["people"]))


@api_view(["PATCH","DELETE"])
@transaction.atomic
def task_detail(request,wid,tid):
    m=membership(request,wid,"tasks",True); t=get_object_or_404(Task,wedding=m.wedding,pk=tid)
    if request.method=="DELETE": t.delete(); return Response(status=204)
    save_task(t,data_dict(request)); return Response(task_json(t))


def visible_items(m,module):
    query=PlanningItem.objects.filter(wedding=m.wedding,module=module)
    if not is_owner(m):
        query=query.filter(Q(visibility="all")|Q(created_by=m.user)|
                           Q(visibility="custom",allowed_users=m.user)|
                           Q(visibility="couple",wedding__membership__user=m.user,wedding__membership__person__roles__kind="partner")).distinct()
    else:
        # Owner access does not override another user's private record.
        query=query.filter(Q(visibility="all")|Q(visibility="couple")|Q(created_by=m.user)|Q(visibility="custom",allowed_users=m.user)).distinct()
    return query


def item_json(x):
    return {"id":str(x.id),"name":x.name,"category":x.category,"status":x.status,
            "deadline":x.deadline,"notes":x.notes,"visibility":x.visibility,"details":x.details,
            "events":[str(v) for v in x.events.values_list("id",flat=True)],
            "people":[str(v) for v in x.people.values_list("id",flat=True)],
            "attachments":[{"id":str(a.id),"name":a.original_name,"size":a.size} for a in x.attachments.all()]}


@api_view(["GET","POST"])
@transaction.atomic
def records(request,wid,module):
    if module not in RECORD_MODULES: fail("Unknown module.")
    m=membership(request,wid,module,request.method=="POST")
    if request.method=="GET":
        return Response([item_json(x) for x in visible_items(m,module).order_by("created_at")])
    x=PlanningItem(wedding=m.wedding,module=module,created_by=request.user)
    save_item(x,data_dict(request)); return Response(item_json(x),status=201)


def save_item(x,d):
    for key,limit in [("name",200),("category",100),("status",100),("notes",10000)]:
        if key in d: setattr(x,key,text(d,key,limit))
    if not x.name: fail("Name required.")
    if "deadline" in d: x.deadline=day(d["deadline"])
    if "visibility" in d:
        if d["visibility"] not in ("all","couple","private","custom"): fail("Invalid visibility.")
        x.visibility=d["visibility"]
    if "details" in d:
        details=d["details"]
        if not isinstance(details,dict): fail("Invalid details.")
        if x.module=="seating": validate_seating(x.wedding,details)
        x.details=details
    x.save()
    if "events" in d: x.events.set(scoped_links(Event,x.wedding,d["events"]))
    if "people" in d: x.people.set(scoped_links(Person,x.wedding,d["people"]))
    if x.module=="seating" and "details" in d:
        assigned=[p for t in x.details.get("tables",[]) for p in t.get("assigned",[])]
        x.people.set(scoped_links(Person,x.wedding,assigned))


def validate_seating(w,details):
    try:
        width=float(details.get("width",30)); length=float(details.get("length",30))
        if not 0<width<=10000 or not 0<length<=10000: raise ValueError
        tables=details.get("tables",[])
        if not isinstance(tables,list) or len(tables)>300: raise ValueError
        assigned=[]
        for t in tables:
            if t["shape"] not in ("circle","square","rectangle"): raise ValueError
            capacity=int(t["capacity"])
            if not 1<=capacity<=100 or len(t.get("assigned",[]))>capacity: raise ValueError
            if not 0<=float(t["x"])<=width or not 0<=float(t["y"])<=length: raise ValueError
            assigned+=t.get("assigned",[])
        if len(assigned)!=len(set(assigned)): fail("A participant is assigned more than once.")
        scoped_links(Person,w,assigned)
    except (KeyError,TypeError,ValueError): fail("Invalid seating layout.")


@api_view(["PATCH","DELETE"])
@transaction.atomic
def record_detail(request,wid,module,rid):
    if module not in RECORD_MODULES: fail("Unknown module.")
    m=membership(request,wid,module,True); x=get_object_or_404(visible_items(m,module),pk=rid)
    if x.visibility!="all" and x.created_by_id!=request.user.pk and not is_owner(m):
        raise PermissionDenied()
    if request.method=="DELETE":
        for a in x.attachments.all():
            storage,name=a.file.storage,a.file.name
            transaction.on_commit(lambda s=storage,n=name:s.delete(n))
        x.delete(); return Response(status=204)
    save_item(x,data_dict(request)); return Response(item_json(x))


@api_view(["POST"])
def upload(request,wid,module,rid):
    m=membership(request,wid,module,True)
    x=get_object_or_404(visible_items(m,module),pk=rid)
    if x.created_by_id!=request.user.pk and x.visibility!="all" and not is_owner(m): raise PermissionDenied()
    f=request.FILES.get("file")
    if not f or f.size>25*1024*1024: fail("Select a file no larger than 25 MB.")
    a=Attachment.objects.create(record=x,file=f,original_name=Path(f.name).name[:255],size=f.size)
    return Response({"id":str(a.id),"name":a.original_name,"size":a.size},status=201)


@api_view(["GET","DELETE"])
@transaction.atomic
def attachment(request,wid,module,rid,aid):
    m=membership(request,wid,module,request.method=="DELETE")
    x=get_object_or_404(visible_items(m,module),pk=rid)
    a=get_object_or_404(Attachment,record=x,pk=aid)
    if request.method=="DELETE":
        storage,name=a.file.storage,a.file.name
        a.delete(); transaction.on_commit(lambda:storage.delete(name)); return Response(status=204)
    response=FileResponse(a.file.open("rb"),as_attachment=True,filename=a.original_name)
    response["Cache-Control"]="private, no-store"
    return response


@api_view(["GET","POST"])
@transaction.atomic
def rsvps(request,wid):
    m=membership(request,wid,"invitations",request.method=="POST")
    if request.method=="POST":
        d=data_dict(request)
        p=get_object_or_404(Person,wedding=m.wedding,pk=d.get("person"))
        e=get_object_or_404(Event,wedding=m.wedding,pk=d.get("event"))
        status=d.get("status","pending")
        if status not in ("pending","yes","no"): fail("Invalid RSVP.")
        GuestResponse.objects.update_or_create(wedding=m.wedding,person=p,event=e,
            defaults={"status":status,"meal":text(d,"meal",200),"dietary":text(d,"dietary",500),"notes":text(d,"notes",10000)})
    return Response([{"id":str(x.id),"person":str(x.person_id),"event":str(x.event_id),
                     "status":x.status,"meal":x.meal,"dietary":x.dietary,"notes":x.notes}
                     for x in GuestResponse.objects.filter(wedding=m.wedding)])


@api_view(["POST"])
@transaction.atomic
def invitation_group(request,wid):
    m=membership(request,wid,"guests",True); d=data_dict(request)
    names=d.get("names",[]); kind=d.get("kind","individual")
    if kind not in ("individual","household") or not isinstance(names,list) or not names or len(names)>1000: fail("Invalid group.")
    if kind=="individual" and len(names)>2: fail("At most two people in an individual invitation.")
    plus=bool(d.get("plus_one"))
    if plus and (kind=="household" or len(names)!=1): fail("An unnamed plus-one is only allowed with a single named guest.")
    people=[create_person(m.wedding,{"name":n}) for n in names]
    if plus: people.append(create_person(m.wedding,{"name":"Unnamed +1","notes":"Reserved plus-one place"}))
    x=PlanningItem.objects.create(wedding=m.wedding,module="invitations",created_by=request.user,
        name=text(d,"name") or " & ".join(names)[:200],status="Not sent",
        details={"group_type":kind,"plus_one":plus,"address":text(d,"address",500)})
    x.people.set(people)
    return Response(item_json(x),status=201)


@api_view(["GET","PATCH"])
def dashboard(request,wid):
    m=membership(request,wid); w=m.wedding
    if request.method=="PATCH":
        d=data_dict(request); layout=d.get("layout")
        if not isinstance(layout,list) or any(not isinstance(x,dict) or x.get("id") not in WIDGETS or not isinstance(x.get("wide"),bool) for x in layout):
            fail("Invalid widget layout.")
        if len({x["id"] for x in layout})!=len(layout): fail("Duplicate widget.")
        m.dashboard_layout=layout; m.save(update_fields=["dashboard_layout"])
    def can(module):
        return is_owner(m) or m.module_permissions.get(module) in ("view","edit")
    task_counts=Task.counts_for(w) if can("tasks") else None
    upcoming=[task_json(x) for x in Task.objects.filter(wedding=w,deadline__isnull=False).exclude(status="complete").order_by("deadline")[:5]] if can("tasks") else []
    budget=None
    if can("budget"):
        total=Decimal(0); paid=Decimal(0)
        for item in visible_items(m,"budget"):
            try: total+=Decimal(str(item.details.get("amount",0) or 0)); paid+=Decimal(str(item.details.get("paid",0) or 0))
            except InvalidOperation: pass
        budget={"committed":str(total),"paid":str(paid),"target":w.planning_preferences.get("budget","")}
    responses=None
    if can("invitations"):
        rs=GuestResponse.objects.filter(wedding=w)
        responses={s:rs.filter(status=s).count() for s in ("yes","no","pending")}
    return Response({"layout":m.dashboard_layout,"tasks":task_counts,"due_next":upcoming,
        "budget":budget,"rsvps":responses,"events":[event_json(x) for x in Event.objects.filter(wedding=w,starts_at__isnull=False).order_by("starts_at")[:6]] if can("calendar") or can("events") else []})


@api_view(["GET"])
def ical(request,wid,eid):
    m=membership(request,wid,"events"); e=get_object_or_404(Event,wedding=m.wedding,pk=eid)
    if not e.starts_at: fail("Set a date before exporting.")
    def esc(s): return str(s).replace("\\","\\\\").replace("\r","").replace("\n","\\n").replace(",","\\,").replace(";","\\;")
    from datetime import timezone as dtz
    def stamp(t): return t.astimezone(dtz.utc).strftime("%Y%m%dT%H%M%SZ")
    lines=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//Queerly Beloved//EN","BEGIN:VEVENT",
           "UID:"+str(e.id)+"@queerly-beloved","DTSTAMP:"+stamp(timezone.now()),"DTSTART:"+stamp(e.starts_at),
           "SUMMARY:"+esc(e.name),"LOCATION:"+esc(e.location),"DESCRIPTION:"+esc(e.notes)]
    if e.ends_at: lines.append("DTEND:"+stamp(e.ends_at))
    lines+=["END:VEVENT","END:VCALENDAR"]
    response=HttpResponse("\r\n".join(lines)+"\r\n",content_type="text/calendar")
    response["Content-Disposition"]='attachment; filename="event.ics"'
    return response
