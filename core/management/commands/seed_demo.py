"""Seed SkillBridge with categories, demo members, skills and bookings.

Usage:
    python manage.py seed_demo

The command is safe to run again: records are matched by their natural keys
and updated in place. Demo passwords are reset each time so the credentials
listed in README.md always work.
"""

from datetime import time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core.models import Booking, Category, Skill, User

DEMO_PASSWORD = "SkillBridge2026!"
ADMIN_PASSWORD = "SkillBridgeAdmin2026!"

CATEGORIES = [
    {
        "name": "Technology & Code",
        "slug": "technology-code",
        "icon": "💻",
        "tone": Category.Tone.COBALT,
        "description": "Web, data, devices and digital confidence.",
    },
    {
        "name": "Creative Arts",
        "slug": "creative-arts",
        "icon": "🎨",
        "tone": Category.Tone.CORAL,
        "description": "Drawing, painting, music, writing and making.",
    },
    {
        "name": "Language & Communication",
        "slug": "language-communication",
        "icon": "🗣️",
        "tone": Category.Tone.LILAC,
        "description": "Speak, sign and write with more confidence.",
    },
    {
        "name": "Business & Money",
        "slug": "business-money",
        "icon": "📈",
        "tone": Category.Tone.LIME,
        "description": "Enterprise, finance, marketing and freelancing.",
    },
    {
        "name": "Everyday Life",
        "slug": "everyday-life",
        "icon": "🌿",
        "tone": Category.Tone.SKY,
        "description": "Cooking, gardening, repairs and practical know-how.",
    },
    {
        "name": "Study & Career",
        "slug": "study-career",
        "icon": "🎓",
        "tone": Category.Tone.SUN,
        "description": "Exams, interviews, portfolios and planning.",
    },
]

USERS = [
    {
        "username": "admin",
        "password": ADMIN_PASSWORD,
        "email": "admin@skillbridge.demo",
        "first_name": "SkillBridge",
        "last_name": "Admin",
        "role": User.Role.BOTH,
        "location": "Remote",
        "bio": "Platform administrator for the SkillBridge demo community.",
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "username": "maya",
        "password": DEMO_PASSWORD,
        "email": "maya@skillbridge.demo",
        "first_name": "Maya",
        "last_name": "Chen",
        "role": User.Role.TEACHER,
        "location": "Nairobi, Kenya",
        "bio": "Illustrator and patient watercolour teacher. I love helping people make their first brave mark on paper.",
    },
    {
        "username": "tunde",
        "password": DEMO_PASSWORD,
        "email": "tunde@skillbridge.demo",
        "first_name": "Tunde",
        "last_name": "Balogun",
        "role": User.Role.TEACHER,
        "location": "Lagos, Nigeria · online",
        "bio": "Data analyst who believes spreadsheets should save you time, not steal your weekend.",
    },
    {
        "username": "sofia",
        "password": DEMO_PASSWORD,
        "email": "sofia@skillbridge.demo",
        "first_name": "Sofia",
        "last_name": "Mendes",
        "role": User.Role.TEACHER,
        "location": "Lisbon, Portugal · online",
        "bio": "Language coach from Lisbon. We will speak from lesson one, mistakes and all.",
    },
    {
        "username": "daniel",
        "password": DEMO_PASSWORD,
        "email": "daniel@skillbridge.demo",
        "first_name": "Daniel",
        "last_name": "Kimani",
        "role": User.Role.TEACHER,
        "location": "Nairobi, Kenya",
        "bio": "Community workshop volunteer. If it has a wheel or a wire, I can probably show you how it works.",
    },
    {
        "username": "leila",
        "password": DEMO_PASSWORD,
        "email": "leila@skillbridge.demo",
        "first_name": "Leila",
        "last_name": "Haddad",
        "role": User.Role.TEACHER,
        "location": "Beirut, Lebanon · online",
        "bio": "Brand strategist and freelance mentor. I help good work get chosen, and get paid for.",
    },
    {
        "username": "noah",
        "password": DEMO_PASSWORD,
        "email": "noah@skillbridge.demo",
        "first_name": "Noah",
        "last_name": "Williams",
        "role": User.Role.TEACHER,
        "location": "Nairobi, Kenya",
        "bio": "Hiring manager turned career coach. I help people tell true stories that land in interviews.",
    },
    {
        "username": "amina",
        "password": DEMO_PASSWORD,
        "email": "amina@skillbridge.demo",
        "first_name": "Amina",
        "last_name": "Hassan",
        "role": User.Role.BOTH,
        "location": "Nairobi, Kenya",
        "bio": "Operations coordinator, weekend painter and curious beginner. I believe everyone has something worth teaching.",
    },
    {
        "username": "brian",
        "password": DEMO_PASSWORD,
        "email": "brian@skillbridge.demo",
        "first_name": "Brian",
        "last_name": "Otieno",
        "role": User.Role.LEARNER,
        "location": "Nairobi, Kenya",
        "bio": "New to Nairobi and trying to learn one useful thing every month.",
    },
]

SKILLS = [
    {
        "teacher": "tunde",
        "title": "Spreadsheets that actually work",
        "category": "technology-code",
        "level": Skill.Level.BEGINNER,
        "mode": Skill.Mode.ONLINE,
        "duration_minutes": 60,
        "availability": "Weekday evenings after 7pm",
        "location": "",
        "is_active": True,
        "days_ago": 1,
        "description": (
            "Bring one messy spreadsheet and leave with a tidy, useful one. We will cover "
            "clean tables, three formulas that do the heavy lifting, filters and a simple "
            "summary chart you can reuse every month."
        ),
    },
    {
        "teacher": "maya",
        "title": "Beginner watercolor postcards",
        "category": "creative-arts",
        "level": Skill.Level.BEGINNER,
        "mode": Skill.Mode.IN_PERSON,
        "duration_minutes": 90,
        "availability": "Saturday mornings, 9–11am",
        "location": "Karura Forest Café, Nairobi",
        "is_active": True,
        "days_ago": 2,
        "description": (
            "A relaxed, hands-on morning for absolute beginners. We will practise washes, "
            "colour mixing and one small landscape, then paint a postcard you can actually "
            "send to someone. All materials are provided."
        ),
    },
    {
        "teacher": "sofia",
        "title": "Conversational Spanish for travel",
        "category": "language-communication",
        "level": Skill.Level.BEGINNER,
        "mode": Skill.Mode.ONLINE,
        "duration_minutes": 45,
        "availability": "Mon, Wed & Fri, 6–8pm",
        "location": "",
        "is_active": True,
        "days_ago": 3,
        "description": (
            "Greet people, order food, ask for directions and recover politely when you get "
            "lost. We will role-play real travel moments and build a small phrasebook in "
            "your own words. No prior Spanish needed."
        ),
    },
    {
        "teacher": "leila",
        "title": "Freelance proposals that win",
        "category": "business-money",
        "level": Skill.Level.INTERMEDIATE,
        "mode": Skill.Mode.ONLINE,
        "duration_minutes": 60,
        "availability": "Tue & Thu lunchtimes, 12–2pm",
        "location": "",
        "is_active": True,
        "days_ago": 4,
        "description": (
            "Turn a client enquiry into a clear proposal that answers the real problem. "
            "Bring a current pitch or project brief and we will tighten the scope, value "
            "section and price so you can send it with confidence."
        ),
    },
    {
        "teacher": "daniel",
        "title": "Bike repair basics",
        "category": "everyday-life",
        "level": Skill.Level.BEGINNER,
        "mode": Skill.Mode.IN_PERSON,
        "duration_minutes": 120,
        "availability": "Saturday mornings, 8–10am",
        "location": "Westlands Community Workshop, Nairobi",
        "is_active": True,
        "days_ago": 5,
        "description": (
            "Learn to fix a flat tyre, adjust brakes and keep your chain running smoothly. "
            "Bring your own bike if you have one, or practise on a workshop bike. We finish "
            "with a quick safety checklist you can do before every ride."
        ),
    },
    {
        "teacher": "noah",
        "title": "Interview storytelling",
        "category": "study-career",
        "level": Skill.Level.BEGINNER,
        "mode": Skill.Mode.HYBRID,
        "duration_minutes": 60,
        "availability": "Weekday evenings after 6pm",
        "location": "Nairobi CBD or video call",
        "is_active": True,
        "days_ago": 6,
        "description": (
            "Practise the five stories interviewers actually want to hear, and shape yours "
            "with a simple situation–action–result structure. We will rehearse one answer "
            "together and record a short practice pitch you can review later."
        ),
    },
    {
        "teacher": "tunde",
        "title": "Your first Python automation",
        "category": "technology-code",
        "level": Skill.Level.BEGINNER,
        "mode": Skill.Mode.ONLINE,
        "duration_minutes": 90,
        "availability": "Tuesday & Thursday evenings, 7–9pm",
        "location": "",
        "is_active": True,
        "days_ago": 7,
        "description": (
            "Write a small Python script that renames a folder of files or tidies a CSV, "
            "without needing a computer science background. We will set up Python, read a "
            "few lines of code and run your first automation before the session ends."
        ),
    },
    {
        "teacher": "maya",
        "title": "Sketching people on the go",
        "category": "creative-arts",
        "level": Skill.Level.INTERMEDIATE,
        "mode": Skill.Mode.IN_PERSON,
        "duration_minutes": 60,
        "availability": "Sunday afternoons, 3–5pm",
        "location": "Nairobi National Museum garden",
        "is_active": True,
        "days_ago": 8,
        "description": (
            "Learn to capture gesture, posture and a likeness in a few lively lines. We will "
            "warm up with fast sketches of each other, then spend time on faces and hands. "
            "Bring a sketchbook and any pencil or pen you enjoy."
        ),
    },
    {
        "teacher": "sofia",
        "title": "Portuguese pronunciation clinic",
        "category": "language-communication",
        "level": Skill.Level.INTERMEDIATE,
        "mode": Skill.Mode.ONLINE,
        "duration_minutes": 45,
        "availability": "Saturday afternoons, 2–4pm",
        "location": "",
        "is_active": True,
        "days_ago": 9,
        "description": (
            "A friendly ear-training session for people who can read some Portuguese but "
            "freeze when speaking. We will untangle nasal sounds, stress patterns and the "
            "trickiest vowels through short drills and read-aloud practice."
        ),
    },
    {
        "teacher": "daniel",
        "title": "Home electrical safety check",
        "category": "everyday-life",
        "level": Skill.Level.BEGINNER,
        "mode": Skill.Mode.IN_PERSON,
        "duration_minutes": 60,
        "availability": "Weekday evenings after 5pm",
        "location": "Westlands Community Workshop, Nairobi",
        "is_active": True,
        "days_ago": 10,
        "description": (
            "Know what to check before you flip a breaker or plug in a new appliance. We "
            "will walk through sockets, extension leads, fuses and warning signs safely on "
            "a practice board. This is a safety-awareness session, not a rewiring course."
        ),
    },
    {
        "teacher": "noah",
        "title": "LinkedOut: a calmer LinkedIn",
        "category": "study-career",
        "level": Skill.Level.BEGINNER,
        "mode": Skill.Mode.ONLINE,
        "duration_minutes": 45,
        "availability": "Sunday evenings, 7–8pm",
        "location": "",
        "is_active": True,
        "days_ago": 11,
        "description": (
            "Make your profile findable without turning into a walking press release. We "
            "will rewrite your headline and About section around real strengths, and set "
            "up a simple routine for reaching out to people you would genuinely like to know."
        ),
    },
    {
        "teacher": "leila",
        "title": "Pricing your creative work",
        "category": "business-money",
        "level": Skill.Level.BEGINNER,
        "mode": Skill.Mode.ONLINE,
        "duration_minutes": 45,
        "availability": "Wednesday lunchtimes, 12–1pm",
        "location": "",
        "is_active": True,
        "days_ago": 12,
        "description": (
            "Stop guessing what to charge. We will work out your real costs, compare a few "
            "pricing models and choose a starting rate you can say out loud without wincing. "
            "Bring a service or product you already sell or plan to sell."
        ),
    },
    {
        "teacher": "maya",
        "title": "Portrait drawing studio",
        "category": "creative-arts",
        "level": Skill.Level.ADVANCED,
        "mode": Skill.Mode.IN_PERSON,
        "duration_minutes": 120,
        "availability": "Sunday mornings, 9–11am",
        "location": "Karura Forest Café, Nairobi",
        "is_active": False,
        "days_ago": 14,
        "description": (
            "A small-group studio session for experienced sketchers who want to slow down "
            "and study proportion, light and expression in a longer portrait sitting. "
            "Currently paused while I update the studio materials."
        ),
    },
]

BOOKINGS = [
    {
        "learner": "amina",
        "skill": "Conversational Spanish for travel",
        "status": Booking.Status.ACCEPTED,
        "date_offset": 3,
        "time": time(18, 30),
        "message": (
            "We are travelling to Spain next month. I can order coffee and say hello, but I "
            "freeze when someone answers quickly. I would love to practise short travel "
            "conversations without feeling silly."
        ),
    },
    {
        "learner": "amina",
        "skill": "Beginner watercolor postcards",
        "status": Booking.Status.PENDING,
        "date_offset": 5,
        "time": time(10, 0),
        "message": (
            "I have never painted with watercolours before and I am a little nervous about "
            "mixing colours. I would love to paint a small postcard for my sister's birthday."
        ),
    },
    {
        "learner": "amina",
        "skill": "Spreadsheets that actually work",
        "status": Booking.Status.COMPLETED,
        "date_offset": -10,
        "time": time(19, 0),
        "message": (
            "I track our team's supply orders in a messy sheet with too many tabs. I want "
            "to learn how to build one clean monthly summary without copying and pasting."
        ),
    },
    {
        "learner": "brian",
        "skill": "Spreadsheets that actually work",
        "status": Booking.Status.PENDING,
        "date_offset": 4,
        "time": time(19, 0),
        "message": (
            "My new role needs a monthly report for the regional manager. I can do basic "
            "sums, but filters and charts still confuse me. Could we use one of my sample "
            "sheets during the session?"
        ),
    },
    {
        "learner": "brian",
        "skill": "Beginner watercolor postcards",
        "status": Booking.Status.ACCEPTED,
        "date_offset": 6,
        "time": time(11, 0),
        "message": (
            "I want to try something creative that is not on a screen. Complete beginner "
            "here. I am excited to learn how to mix colours and make a postcard for my mum."
        ),
    },
    {
        "learner": "brian",
        "skill": "Freelance proposals that win",
        "status": Booking.Status.DECLINED,
        "date_offset": 2,
        "time": time(13, 0),
        "message": (
            "I am just starting freelance web design and have not written a proposal yet. "
            "I would like to see a simple template and understand how to price a first project."
        ),
    },
]


class Command(BaseCommand):
    help = "Seed the PostgreSQL database with SkillBridge demo data."

    @transaction.atomic
    def handle(self, *args, **options):
        now = timezone.now()
        today = timezone.localdate()

        categories = {}
        for data in CATEGORIES:
            category, _created = Category.objects.update_or_create(
                slug=data["slug"],
                defaults={**data},
            )
            categories[data["slug"]] = category

        users = {}
        for data in USERS:
            username = data["username"]
            password = data["password"]
            defaults = {key: value for key, value in data.items() if key not in {"username", "password"}}
            defaults["is_active"] = True
            user, _created = User.objects.update_or_create(username=username, defaults=defaults)
            if not user.check_password(password):
                user.set_password(password)
                user.save(update_fields=["password"])
            users[username] = user

        skills = {}
        for index, data in enumerate(SKILLS):
            teacher = users[data["teacher"]]
            category = categories[data["category"]]
            title = data["title"]
            defaults = {
                "category": category,
                "level": data["level"],
                "mode": data["mode"],
                "duration_minutes": data["duration_minutes"],
                "availability": data["availability"],
                "location": data["location"],
                "description": data["description"],
                "is_active": data["is_active"],
            }
            skill, _created = Skill.objects.update_or_create(
                teacher=teacher,
                title=title,
                defaults=defaults,
            )
            Skill.objects.filter(pk=skill.pk).update(
                created_at=now - timedelta(days=data["days_ago"], hours=index)
            )
            skills[title] = skill

        for data in BOOKINGS:
            learner = users[data["learner"]]
            skill = skills[data["skill"]]
            booking = (
                Booking.objects.filter(learner=learner, skill=skill)
                .order_by("pk")
                .first()
            )
            if booking is None:
                booking = Booking(learner=learner, skill=skill)
            booking.teacher = skill.teacher
            booking.preferred_date = today + timedelta(days=data["date_offset"])
            booking.preferred_time = data["time"]
            booking.message = data["message"]
            booking.status = data["status"]
            booking.save()

        self.stdout.write(
            self.style.SUCCESS(
                "SkillBridge demo data is ready:\n"
                f"  Categories: {len(categories)}\n"
                f"  Members:    {len(users)} (including admin)\n"
                f"  Skills:     {len(skills)} ({sum(1 for s in skills.values() if s.is_active)} published)\n"
                f"  Bookings:   {len(BOOKINGS)}\n"
                f"  Demo password for maya/tunde/sofia/daniel/leila/noah/amina/brian: {DEMO_PASSWORD}\n"
                f"  Admin login: admin / {ADMIN_PASSWORD}"
            )
        )
