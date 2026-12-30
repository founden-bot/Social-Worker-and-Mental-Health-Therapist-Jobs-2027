#!/usr/bin/env python3
"""Rebuilds a public list of care jobs outside nursing, state by state, from the file CareJobs.Now publishes: README.md, one page
per state, per city, per kind of job and per employer, and the same rows as data. Standard library only.

    LIST=therapy|mental-health|respiratory-surgical|imaging-lab|medical-assistant|new-grad python3 update.py

Which jobs are on it, their order, pay and addresses come from that file (https://carejobs.now/clinical-jobs-by-state.json).
This script only lays them out, and writes nothing when the file looks broken, so the last good list stays.

A PAGE ENDS AT 90,000 CHARACTERS. An AI assistant reads the first 100,000 of a page and no more, so a longer one hides its own
end from the people asking (29 Dec 2026). The state pages hold every row.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request

SITE = "https://carejobs.now"
OWNER = "founden-bot"
ROOT = os.environ.get("ROOT", os.path.dirname(os.path.abspath(__file__)))
PAGE_CHARS = 90_000
OWN_PAGE = 5        # an employer or a kind of job has its own page from this many jobs
PAGE_ROWS = 200     # rows of a page that spans the country
CITIES_SHOWN = 60   # cities the front page names; each state's page names all of its own

LISTS = {
    "therapy": {
        "repo": "Physical-Therapist-OT-and-SLP-Jobs-2027", "tag": "therapy-jobs-list", "fewest": (400, 40),
        "title": "Physical Therapist, OT and SLP Jobs by State, 2027", "what": "therapy jobs", "short": "Physical Therapist, OT and SLP Jobs",
        "intro": "Open jobs for physical therapists (PT), physical therapist assistants (PTA), occupational therapists (OT), occupational therapy assistants (COTA) and speech-language pathologists (SLP) at US hospitals, outpatient clinics, schools, home health and nursing homes, by state, with the pay each posting states.",
        "before": "Your license has to be valid where the patients are. A PT or PTA can work in the states of the PT Compact on a privilege bought there; occupational therapy and speech-language pathology have newer compacts of their own, so check which states issue privileges yet. Read the posting for the setting and the productivity it expects.",
        "topics": ["physical-therapy", "occupational-therapy", "speech-language-pathology", "physical-therapist", "jobs"],
        "guides": [
            ("PT license by state: fees, exams and the PT Compact", "/physical-therapist-license-by-state"),
            ("PT Compact states and what a privilege costs", "/pt-compact-states"),
            ("OT Compact states: which issue privileges", "/ot-compact-states"),
            ("SLP Compact states: which issue privileges", "/slp-compact-states"),
            ("Hospitals that hire therapists", "/hospitals-hiring-therapists"),
            ("Travel contract or staff job: what each pays", "/travel-or-staff"),
        ],
    },
    "mental-health": {
        "repo": "Social-Worker-and-Mental-Health-Therapist-Jobs-2027", "tag": "mental-health-jobs-list", "fewest": (400, 40),
        "title": "Social Worker, Therapist and Behavioral Health Jobs by State, 2027", "what": "social work and mental health jobs", "short": "Social Worker, Therapist and Behavioral Health Jobs",
        "intro": "Open jobs for social workers (LCSW, LMSW), mental health therapists and counselors (LMFT, LPC, LMHC), behavior analysts (BCBA), registered behavior technicians (RBT), behavioral health technicians and psychologists, by state, with the pay each posting states.",
        "before": "Each state gives its own license to practice on your own (LCSW, LMFT, LPC or LMHC, psychologist). Many postings also take associates who still work under supervision toward theirs, so read which license it asks for. An RBT needs a high school diploma, a 40-hour training and an exam; a BCBA a master's degree.",
        "topics": ["social-work", "mental-health", "therapist", "bcba", "jobs"],
        "guides": [
            ("What mental health therapists earn, state by state", "/salaries/mental-health-therapist"),
            ("What registered behavior technicians earn", "/salaries/registered-behavior-technician"),
            ("Psychiatric hospitals and behavioral health employers that hire", "/behavioral-health-and-psychiatric-hospital-jobs"),
            ("Employers whose sites are approved for NHSC loan repayment", "/nhsc-loan-repayment-jobs"),
            ("Jobs in schools", "/school-healthcare-jobs"),
        ],
    },
    "respiratory-surgical": {
        "repo": "Respiratory-Therapist-and-Surgical-Tech-Jobs-2027", "tag": "respiratory-surgical-jobs-list", "fewest": (400, 40),
        "title": "Respiratory Therapist and Surgical Tech Jobs by State, 2027", "what": "respiratory therapist and surgical tech jobs", "short": "Respiratory Therapist and Surgical Tech Jobs",
        "intro": "Open jobs for respiratory therapists (RRT, CRT), surgical technologists (CST) and sterile processing technicians at US hospitals, surgery centers and staffing agencies, by state, with the pay each posting states.",
        "before": "Almost every state licenses respiratory therapists, and most hospitals ask for the RRT. Surgical technologists are certified (CST) more often than licensed, so read which certificate the posting asks for, and whether it takes new graduates.",
        "topics": ["respiratory-therapist", "surgical-technologist", "sterile-processing", "hospital", "jobs"],
        "guides": [
            ("Respiratory therapist license, state by state", "/respiratory-therapist-license-by-state"),
            ("What surgical technologists earn, state by state", "/salaries/surgical-technologist"),
            ("Travel contracts, with the weekly pay", "/travel-healthcare-jobs"),
            ("Travel contract or staff job: what each pays", "/travel-or-staff"),
            ("How hospitals interview, and what they ask", "/hospital-interviews"),
        ],
    },
    "imaging-lab": {
        "repo": "Radiology-Ultrasound-and-Lab-Tech-Jobs-2027", "tag": "imaging-lab-jobs-list", "fewest": (400, 40),
        "title": "Radiology, Ultrasound and Lab Tech Jobs by State, 2027", "what": "imaging and laboratory jobs", "short": "Radiology, Ultrasound and Lab Tech Jobs",
        "intro": "Open jobs for radiologic technologists (X-ray, CT, mammography, interventional), MRI technologists, sonographers, medical laboratory scientists (MLS), medical laboratory technicians (MLT) and phlebotomists, by state, with the pay each posting states.",
        "before": "Most states license radiographers, and employers ask for ARRT registration (ARDMS for most ultrasound jobs). Some states, California, Florida and New York among them, license laboratory staff; elsewhere employers usually ask for an ASCP or AMT certification.",
        "topics": ["radiology", "ultrasound", "medical-laboratory", "phlebotomy", "jobs"],
        "guides": [
            ("Which states license radiographers, CT and MRI", "/radiologic-technologist-license-by-state"),
            ("Jobs that train rad techs in CT or MRI", "/ct-and-mri-cross-training-jobs"),
            ("Laboratory jobs by the certification they ask for", "/lab-jobs-by-certification"),
            ("What sonographers earn, state by state", "/salaries/sonographer"),
            ("What medical laboratory scientists earn, state by state", "/salaries/medical-laboratory-scientist"),
            ("Travel contract or staff job: what each pays", "/travel-or-staff"),
        ],
    },
    "medical-assistant": {
        "repo": "Medical-Assistant-Jobs-2027", "tag": "medical-assistant-jobs-list", "fewest": (400, 40),
        "title": "Medical Assistant Jobs by State, 2027", "what": "medical assistant jobs", "short": "Medical Assistant Jobs",
        "intro": "Open medical assistant jobs at US clinics, doctors' offices, urgent care centers and hospitals, by state, with the pay each posting states.",
        "before": "Most states do not license medical assistants. Many employers ask for a certification (CMA, RMA or CCMA) and some train on the job; Washington State has a credential of its own. Read the posting for the specialty, the languages and whether it asks for a certificate.",
        "topics": ["medical-assistant", "healthcare", "clinic", "entry-level", "jobs"],
        "guides": [
            ("Healthcare jobs with paid training", "/paid-training-healthcare-jobs"),
            ("Healthcare jobs you can start without a certificate", "/healthcare-jobs-without-certification"),
            ("Entry-level healthcare jobs", "/entry-level-healthcare-jobs"),
            ("How hospitals interview, and what they ask", "/hospital-interviews"),
        ],
    },
    "new-grad": {
        "repo": "2027-New-Grad-and-Student-Healthcare-Jobs", "tag": "new-grad-allied-jobs-list", "fewest": (250, 25),
        "title": "New Grad and Student Healthcare Jobs outside Nursing, 2027", "what": "new graduate and student jobs outside nursing", "short": "New Grad and Student Healthcare Jobs",
        "intro": "Open jobs, internships, residencies and fellowships whose posting is for new graduates or students in therapy, pharmacy, mental health, imaging, laboratory and other care work outside nursing, by state and by field.",
        "before": "An internship or a student job usually asks that you are enrolled in the program it names; a job for new graduates that you have your license or a date for the exam. The \"For\" column says which of the two a posting is for.",
        "topics": ["new-grad", "internship", "physical-therapy", "pharmacy", "jobs"],
        "guides": [
            ("New graduate jobs outside nursing, with filters", "/new-grad-healthcare-jobs"),
            ("Healthcare internships and student jobs, with filters", "/healthcare-internships"),
            ("How hospitals interview, and what they ask", "/hospital-interviews"),
            ("Resume help for healthcare workers", "/healthcare-resume-help"),
            ("Employers that help with tuition and student loans", "/tuition-reimbursement-and-student-loan-help"),
        ],
        "groups": {
            "therapy-rehab": "Therapy and rehabilitation", "mental-health": "Mental health and social work", "pharmacy": "Pharmacy", "imaging": "Imaging",
            "allied-health": "Optometry, nutrition and other fields", "surgical-techs": "Surgical technology", "caregivers": "Caregiving", "medical-assistants": "Medical assisting",
            "admin": "Healthcare administration", "lab": "Laboratory", "dental": "Dental", "emts-paramedics": "EMT and paramedic",
        },
    },
    "caregiver": {
        "repo": "Caregiver-and-Home-Health-Aide-Jobs-2027", "tag": "caregiver-jobs-list", "fewest": (400, 40),
        "title": "Caregiver, Home Health Aide and DSP Jobs by State, 2027", "what": "caregiver and home health aide jobs", "short": "Caregiver, Home Health Aide and DSP Jobs",
        "intro": "Open jobs for caregivers, home health aides (HHA), personal care aides (PCA) and direct support professionals (DSP) at US home care agencies, senior living communities and health systems, by state, with the pay each posting states.",
        "before": "Requirements vary by state and setting. Many home care agencies hire caregivers with no certificate and offer paid on-the-job training; Medicare-certified home health agencies ask for a state HHA certificate (usually 75 hours of training). Read the posting for shift schedules, mileage reimbursement, and state minimum wage floors.",
        "topics": ["caregiver", "home-health-aide", "direct-support-professional", "senior-care", "jobs"],
        "guides": [
            ("2027 caregiver minimum wage by state", "/caregiver-minimum-wage"),
            ("Home health aide (HHA) certification by state", "/home-health-aide-certification-by-state"),
            ("Healthcare jobs with paid training", "/paid-training-healthcare-jobs"),
            ("Healthcare jobs you can start without a certificate", "/healthcare-jobs-without-certification"),
            ("Healthcare jobs paying $20+ an hour without a degree", "/healthcare-jobs-by-hourly-pay"),
            ("Home health and hospice jobs", "/home-health-and-hospice-jobs"),
        ],
    },
    "pharmacy": {
        "repo": "Pharmacist-and-Pharmacy-Technician-Jobs-2027", "tag": "pharmacy-jobs-list", "fewest": (400, 40),
        "title": "Pharmacist and Pharmacy Technician Jobs by State, 2027", "what": "pharmacist and pharmacy technician jobs", "short": "Pharmacist and Pharmacy Technician Jobs",
        "intro": "Open jobs for pharmacists (PharmD, RPh) and pharmacy technicians (CPhT) at US hospitals, retail pharmacies, health systems, infusion centers and specialty pharmacies, by state, with the pay each posting states.",
        "before": "Every state licenses pharmacists (PharmD plus NAPLEX and MPJE or state law exam). Most states register or license pharmacy technicians, and hospitals often ask for national PTCB (CPhT) or ExCPT certification, while many retail pharmacies train on the job toward it.",
        "topics": ["pharmacist", "pharmacy-technician", "pharmacy", "hospital-pharmacy", "jobs"],
        "guides": [
            ("What pharmacy technicians earn, state by state", "/salaries/pharmacy-technician"),
            ("Retail pharmacy jobs", "/retail-pharmacy-jobs"),
            ("Healthcare jobs with paid training", "/paid-training-healthcare-jobs"),
            ("Healthcare jobs without a degree", "/healthcare-jobs-without-a-degree"),
            ("Employers that help with tuition and student loans", "/tuition-reimbursement-and-student-loan-help"),
            ("How hospitals interview, and what they ask", "/hospital-interviews"),
        ],
    },
    "front-office": {
        "repo": "Healthcare-Front-Office-Billing-and-Scheduling-Jobs-2027", "tag": "front-office-jobs-list", "fewest": (400, 40),
        "title": "Healthcare Front Office, Scheduling, Billing and Coding Jobs by State, 2027", "what": "healthcare front office, scheduling, billing and coding jobs", "short": "Healthcare Front Office, Billing and Scheduling Jobs",
        "intro": "Open jobs for patient access representatives, medical receptionists, medical secretaries, medical schedulers, health unit coordinators, medical coders (CPC, CCS), medical billers and health information technicians (RHIT) at US hospitals and clinics, by state, with the pay each posting states.",
        "before": "Patient access, scheduling and medical receptionist roles rarely require a license and often hire entry-level candidates with customer service or EHR experience. Medical coding roles usually ask for AAPC (CPC) or AHIMA (CCS, RHIT) credentials, and many billing, scheduling and HIM jobs are remote.",
        "topics": ["medical-coding", "medical-billing", "patient-access", "healthcare-admin", "jobs"],
        "guides": [
            ("What medical coders earn, state by state", "/salaries/medical-coder"),
            ("What medical billers earn, state by state", "/salaries/medical-biller"),
            ("What medical receptionists earn, state by state", "/salaries/medical-receptionist"),
            ("Remote and work-from-home healthcare jobs", "/work-from-home"),
            ("Healthcare jobs without direct patient contact", "/healthcare-jobs-without-patient-contact"),
            ("Monday to Friday healthcare jobs", "/monday-to-friday-healthcare-jobs"),
            ("Clinic and physician office jobs", "/clinic-and-physician-office-jobs"),
        ],
    },
    "dental": {
        "repo": "Dental-Assistant-Hygienist-and-Dentist-Jobs-2027", "tag": "dental-jobs-list", "fewest": (250, 40),
        "title": "Dental Assistant, Dental Hygienist and Dentist Jobs by State, 2027", "what": "dental assistant, dental hygienist and dentist jobs", "short": "Dental Assistant, Hygienist and Dentist Jobs",
        "intro": "Open jobs for dental assistants (RDA, CDA), dental hygienists (RDH) and dentists (DDS, DMD) at US dental practices, community health centers, hospitals and DSOs, by state, with the pay each posting states.",
        "before": "Every state licenses dentists and dental hygienists. Dental assistant rules vary widely: many states allow entry-level training on the job for chairside assisting, while expanded functions (EFDA) and X-ray certification require state registration or DANB (CDA) credentials.",
        "topics": ["dental-assistant", "dental-hygienist", "dentist", "dental", "jobs"],
        "guides": [
            ("What dental hygienists earn, state by state", "/salaries/dental-hygienist"),
            ("What dentists earn, state by state", "/salaries/dentist"),
            ("Dental office and DSO jobs", "/dental-office-jobs"),
            ("Healthcare jobs with paid training", "/paid-training-healthcare-jobs"),
            ("Healthcare jobs you can start without a certificate", "/healthcare-jobs-without-certification"),
            ("Monday to Friday healthcare jobs", "/monday-to-friday-healthcare-jobs"),
        ],
    },
}
NURSING = [
    ("Registered nurse (RN) jobs by state", "Registered-Nurse-Jobs-2027"), ("LPN and LVN jobs by state", "LPN-LVN-Jobs-2027"), ("Travel nurse jobs by state", "Travel-Nurse-Jobs-2027"),
    ("New grad nurse jobs and residencies", "2027-New-Grad-Nurse-Jobs"),
]


def text(value):
    """A title or a name as one plain table cell: no table, link, emphasis or template marks of its own."""
    value = re.sub(r"\s+", " ", str(value or "")).strip()
    value = value.replace("|", "/").replace("[", "(").replace("]", ")").replace("{", "(").replace("}", ")")
    value = value.replace("<", "").replace(">", "").replace("`", "'").replace("\u2014", "-")
    return re.sub(r"([*_~#\\])", r"\\\1", value)


def day(iso, year=False):
    d = dt.date.fromisoformat(iso)
    year = year or abs((dt.date.today() - d).days) > 300
    return f"{d.strftime('%b')} {d.day}{', ' + str(d.year) if year else ''}"


def pay(job):
    """The posting's own pay line, in plain dashes."""
    return text((job["pay"] or "").replace("–", "-").replace("\\", ""))


def usd(n):
    return f"${n:,.2f}"


def capital(name):
    return name[:1].upper() + name[1:]


def headed(name):
    """A kind of job as a title writes it: "CT Tech", "Physical Therapist"."""
    return re.sub(r"(?<![A-Za-z])(?!and |of )[a-z]", lambda m: m.group().upper(), name)


def lower(name):
    """A name inside a sentence: "phlebotomists", but "MRI technologists"."""
    return name if name[1:2].isupper() else name[:1].lower() + name[1:]


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def towns(where, code):
    """The cities of one state a row names: "Houston, TX", "Kansas City and Lee's Summit, MO", "Shelton, Wallingford and 1 more, CT"."""
    m = re.fullmatch(r"(.+), " + code + r"(?: and \d+ more.*)?", where)
    return [t for t in re.split(r", | and ", m.group(1)) if t and not re.fullmatch(r"\d+ more", t)] if m else []


def across(codes):
    """How many states, the District of Columbia said apart."""
    n = len(set(codes) - {"DC"})
    return f"{n} state{'s' if n != 1 else ''}" + (" and Washington, DC" if "DC" in codes and n else "")


def names(items, n):
    return ", ".join(items[:n]) + (" and others" if len(items) > n else "")


def band(hourly):
    return " to ".join(dict.fromkeys((usd(hourly["p25"]), usd(hourly["p75"])))) if hourly else ""


def read_source(source):
    """The file, asked three times: a night's store or a deploy can be busy for a minute."""
    if not source.startswith("http"):
        with open(source) as f:
            return json.load(f)
    for wait in (30, 90, None):
        try:
            req = urllib.request.Request(source, headers={"User-Agent": "carejobsnow-public-list/1.0", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except (OSError, ValueError) as e:
            if wait is None:
                sys.exit(f"{source} could not be read ({e}): keeping the last list")
            time.sleep(wait)


def main():
    kind = os.environ.get("LIST")
    if kind not in LISTS:
        sys.exit(f"LIST must be one of {', '.join(LISTS)}")
    me, students = LISTS[kind], kind == "new-grad"
    doc = read_source(os.environ.get("SOURCE") or f"{SITE}/clinical-jobs-by-state.json?list={kind}")
    groups = doc["groups"]
    for g in groups:
        g["name"] = me.get("groups", {}).get(g["group"], g["name"])
    several = len(groups) > 1

    def link(url):
        base, _, section = (url if url.startswith("http") else SITE + url).partition("#")
        return f"{base}{'&' if '?' in base else '?'}utm_source=github&utm_medium={me['tag']}{'#' + section if section else ''}"

    # A state holds one entry per kind of job; a job of several states or kinds is one job.
    states, jobs = {}, {}
    for g in groups:
        for s in g["states"]:
            here = states.setdefault(s["code"], {"code": s["code"], "name": s["name"], "slug": s["slug"], "groups": []})
            here["groups"].append({**s, "group": g["group"], "label": g["name"]})
            for j in s["jobs"]:
                job = jobs.setdefault(j["url"], {**j, "states": [], "groups": []})
                job["states"].append(s["code"])
                if g["group"] not in job["groups"]:
                    job["groups"].append(g["group"])
    ordered = sorted(states.values(), key=lambda s: s["name"])
    if len(jobs) < me["fewest"][0] or len(ordered) < me["fewest"][1]:
        sys.exit(f"{len(jobs)} jobs in {len(ordered)} states read: keeping the last list")
    read = day(doc["read"], year=True)
    total = sum(g["open"] for g in groups)
    everyone = list(jobs.values())

    def rows(some, place=True, employer=True):
        head = ["Employer"] * employer + ["Job"] + ["For"] * students + ["Where"] * place + ["Pay in the posting", "Posted on"]
        out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        for j in some:
            cells = [text(j["employer"])] * employer + [f"[{text(j['title'])}]({link(j['url'])})"] + [capital(j.get("for", ""))] * students \
                + [text(j["where"])] * place + [pay(j), day(j["posted"])]
            out.append("| " + " | ".join(cells) + " |")
        return out

    written = {}

    def page(path, title, description, build, most):
        """`build(n)` gives the lines with at most n rows in a table: as many as the page has room for."""
        head = ["---", f"title: {json.dumps(title)}", f"description: {json.dumps(description)}", "---", "", f"# {title}", ""]
        for n in range(most, 0, -1):
            body = "\n".join(head + build(n) + [""])
            if len(body) <= PAGE_CHARS:
                written[path] = body
                return
        sys.exit(f"{path} does not fit a page")

    note = f"\"Posted on\" is the day the job was posted, never a last day to apply. Every job here was open when we last read it, on {read}."
    leads = any(j["apply"] for j in everyone)
    order = "Jobs whose page sends you on to that same job come first, then the newest." if leads else "The newest come first."
    back = f"[All {me['what']}](../README.md)"
    employers, specialties, cities = {}, {}, {}
    for s in ordered:
        for j in {j["url"]: j for g in s["groups"] for j in g["jobs"]}.values():
            for t in towns(j["where"], s["code"]):
                cities.setdefault((f"{slug(t)}-{s['code'].lower()}", t, s["code"]), []).append(j)
    slugs = {g["group"] for g in groups}
    for j in everyone:
        employers.setdefault((j["employer_slug"], j["employer"]), []).append(j)
        if j.get("specialty") and j["specialty"]["slug"] not in slugs:
            key, name = j["specialty"]["slug"], j["specialty"]["name"]
            # A short form alone (PTA) is said in full, the way half the people write it.
            specialties.setdefault((key, f"{key.replace('-', ' ')} ({name})" if name.isupper() else name), []).append(j)
    keep = lambda found: sorted(((k, v) for k, v in found.items() if len(v) >= OWN_PAGE), key=lambda x: (-len(x[1]), str(x[0])))
    employers, specialties, cities = keep(employers), keep(specialties), keep(cities)
    first = lambda some: sorted(some, key=lambda j: (not j["apply"], -dt.date.fromisoformat(j["posted"]).toordinal(), j["employer"], j["title"]))

    for s in ordered:
        many, here = sum(g["open"] for g in s["groups"]), [j for g in s["groups"] for j in g["jobs"]]
        biggest = sorted({j["employer"] for j in here}, key=lambda n: (-sum(j["employer"] == n for j in here), n))

        its = [f"[{text(t)}](../cities/{key}.md) ({len(some)})" for (key, t, code), some in cities if code == s["code"]]

        def state_lines(n, s=s, its=its):
            said = [order, "", note, "", f"{back} · [Other states](../README.md#by-state)", ""]
            if its:
                said += ["By city: " + ", ".join(its), ""]
            if len(s["groups"]) > 1:
                said += ["Jump to: " + ", ".join(f"[{g['label']}](#{re.sub(r'[^a-z0-9 -]', '', g['label'].lower()).replace(' ', '-')}) ({g['open']:,})" for g in s["groups"]), ""]
            for g in s["groups"]:
                shown = g["jobs"][:n]
                if len(s["groups"]) > 1:
                    said += [f"## {g['label']}", ""]
                half = f" Half of the hourly pay in these postings is between {usd(g['hourly']['p25'])} and {usd(g['hourly']['p75'])}, with {usd(g['hourly']['median'])} in the middle." if g["hourly"] else ""
                more = f" The {len(shown)} below are some of them: [all of them, with filters]({link(g['url'])})." if len(shown) < g["open"] else f" [The same jobs, with filters]({link(g['url'])})."
                said += [f"**{g['open']:,} open in {s['name']}. Updated {read}.**{half}{more}", "", *rows(shown), ""]
            return said
        page(f"states/{s['slug']}.md", f"{me['short']} in {s['name']} (2027)", f"{many:,} open {me['what']} in {s['name']}, at {names(biggest, 3)}, with the pay each posting states. Updated every day.",
             state_lines, max(len(g["jobs"]) for g in s["groups"]))
    of_code = {s["code"]: s for s in ordered}
    for (key, t, code), some in cities:
        s = of_code[code]
        every = ", ".join(f"[{lower(g['label'])}]({link(g['url'])})" for g in s["groups"]) if several and not students else f"[open them with filters]({link(s['groups'][0]['url'])})"
        page(f"cities/{key}.md", f"{me['short']} in {t}, {code} (2027)", f"{len(some)} open {me['what']} in {t}, {s['name']}, with the pay each posting states. Updated every day.",
             lambda n, some=some, t=t, code=code, s=s, every=every: [
                 f"**{len(some)} open {me['what']} in {text(t)}, {code}, are on this list. Updated {read}.** It holds some of each state's jobs. All of them in {s['name']}: {every}.", "", note, "",
                 f"[This list in {s['name']}](../states/{s['slug']}.md) · {back}", "", *rows(first(some)[:n], place=False)], min(PAGE_ROWS, len(some)))
    for (key, name), some in employers:
        page(f"employers/{key}.md", f"{name}: {me['what']} (2027)", f"Open {me['what']} at {name}, with the pay each posting states. Updated every day.",
             lambda n, some=some, name=name, key=key: [
                 f"**{len(some)} open {me['what']} at {text(name)} on this list. Updated {read}.** [{text(name)} on CareJobs.Now]({link('/employers/' + key)}) has all of its jobs.", "", note, "", back, "",
                 *rows(first(some)[:n], employer=False)], min(PAGE_ROWS, len(some)))

    # One page per kind of job across the country, its states first.
    singular = lambda g: re.sub(r"s$", "", g["name"])
    by_kind = groups if several else []
    paged = [g for g in by_kind if g["open"] >= OWN_PAGE]
    for g in paged:
        some = [j for j in everyone if g["group"] in j["groups"]]
        called = f"{headed(g['name'])} Jobs" if students else f"{headed(singular(g))}{' (' + g['short'] + ')' if g['short'].isupper() else ''} Jobs"

        def kind_lines(n, g=g, some=some):
            half = f" Half of the hourly pay in the postings is between {usd(g['hourly']['p25'])} and {usd(g['hourly']['p75'])}, with {usd(g['hourly']['median'])} in the middle." if g.get("hourly") else ""
            said = [f"**{g['open']:,} open in {across([s['code'] for s in g['states']])}. Updated {read}.**{half} [All of them, with filters]({link(g['url'])}).", "", order, "", note, "",
                    f"{'[Pay, state by state](' + link('/salaries/' + g['group']) + ') · ' if g.get('hourly') else ''}{back} · [Other kinds of job](../README.md#by-kind-of-job)", "", "## By state", ""]
            by_name = sorted(g["states"], key=lambda s: s["name"])
            if any(s["hourly"] for s in by_name):
                said += ["Pay is the middle half of the hourly pay in the state's postings: a quarter pay less, a quarter pay more.", "", "| State | Open jobs | Pay in the postings, an hour |", "|---|---|---|"]
                said += [f"| [{s['name']}](../states/{s['slug']}.md) | {s['open']:,} | {band(s['hourly'])} |" for s in by_name]
            else:
                said += [", ".join(f"[{s['name']}](../states/{s['slug']}.md) ({s['open']:,})" for s in by_name)]
            return said + ["", "## Jobs", "", f"{min(n, len(some))} of them.", "", *rows(first(some)[:n])]
        title = f"{called} for New Graduates and Students (2027)" if students else f"{called} by State (2027)"
        page(f"jobs/{g['group']}.md", title, f"{g['open']:,} open jobs for {'new graduates and students: ' if students else ''}{lower(g['name'])}, by state, with the pay each posting states. Updated every day.",
             kind_lines, min(PAGE_ROWS, len(some)))
    for (key, name), some in specialties:
        page(f"specialties/{key}.md", f"{headed(name)} Jobs (2027)", f"{len(some)} open jobs whose title says {lower(name)}, with the place and the pay each posting states. Updated every day.",
             lambda n, some=some, key=key, name=name: [
                 f"**{len(some)} open jobs on this list whose title names this work, in {across([c for j in some for c in j['states']])}. Updated {read}.**", "", note, "",
                 f"[{capital(name)} jobs, all of them with filters]({link('/occupations/' + key)}) · {back} · [Other specialties](../README.md#by-specialty)", "", *rows(first(some)[:n])], min(PAGE_ROWS, len(some)))

    paid = sum(1 for j in everyone if j["pay"])
    holds = f"This list holds {len(everyone):,} of them, {paid:,} with the pay in the posting" if len(everyone) < total else f"{paid:,} of them state their pay"
    readme = [
        f"# {me['title']}", "", me["intro"], "",
        f"**{total:,} open {me['what']} in {across([s['code'] for s in ordered])}. Updated {read}.** {holds}: open your state for its jobs.", "",
        f"[CareJobs.Now]({link('/')}) reads the job sites of hospitals, clinics, care companies and staffing agencies every night, and this list follows twice a day. A job leaves it when its employer takes it down.", "",
        f"> {note}", "", me["before"], "",
        "Jump to: " + ", ".join((["[by kind of job](#by-kind-of-job)"] if by_kind else []) + ["[by state](#by-state)"] + (["[by city](#by-city)"] if cities else []) + (["[by specialty](#by-specialty)"] if specialties else [])
                                + ["[by employer](#by-employer)", "[jobs](#jobs)"]), "",
    ]
    if by_kind:
        priced = any(g.get("hourly") for g in groups)
        readme += ["## By kind of job", ""] + (["Pay is the middle half of the hourly pay in the postings: a quarter pay less, a quarter pay more.", ""] if priced else [])
        readme += ["| Job | Open jobs |" + (" Pay in the postings, an hour |" if priced else ""), "|---|---|" + ("---|" if priced else "")]
        readme += [f"| {'[' + g['name'] + '](jobs/' + g['group'] + '.md)' if g in paged else g['name']} | {g['open']:,} |" + (f" {band(g.get('hourly'))} |" if priced else "") for g in by_kind] + [""]
    of = lambda s, g: next((x for x in s["groups"] if x["group"] == g["group"]), None)
    readme += ["## By state", ""]
    if students:
        readme += ["| State | Open jobs | Fields with the most |", "|---|---|---|"]
        for s in ordered:
            top = [f"{g['label']} ({g['open']})" for g in sorted(s["groups"], key=lambda g: -g["open"])[:3]]
            readme.append(f"| [{s['name']}](states/{s['slug']}.md) | {sum(g['open'] for g in s['groups']):,} | {', '.join(top)} |")
    elif several:
        readme += ["Open jobs in each state. Its page has the jobs, and the pay for each kind.", "", "| State | " + " | ".join(g["name"] for g in groups) + " |", "|---|" + "---|" * len(groups)]
        for s in ordered:
            readme.append(f"| [{s['name']}](states/{s['slug']}.md) | " + " | ".join(f"{of(s, g)['open']:,}" if of(s, g) else "" for g in groups) + " |")
    else:
        readme += ["Pay is the middle half of the hourly pay in the state's postings: a quarter pay less, a quarter pay more.", "", "| State | Open jobs | Pay in the postings, an hour |", "|---|---|---|"]
        readme += [f"| [{s['name']}](states/{s['slug']}.md) | {s['groups'][0]['open']:,} | {band(s['groups'][0]['hourly'])} |" for s in ordered]
    readme.append("")
    if cities:
        readme += ["## By city", "", ", ".join(f"[{text(t)}, {code}](cities/{key}.md) ({len(some)})" for (key, t, code), some in cities[:CITIES_SHOWN]), ""]
        if len(cities) > CITIES_SHOWN:
            readme += [f"{len(cities) - CITIES_SHOWN} more cities have a page: each state's page names its own.", ""]
    if specialties:
        readme += ["## By specialty", "", ", ".join(f"[{capital(name)}](specialties/{key}.md) ({len(some)})" for (key, name), some in specialties), "",
                   "The counts are of the jobs on this list whose title names the work.", ""]
    readme += ["## By employer", "", ", ".join(f"[{text(name)}](employers/{key}.md) ({len(some)})" for (key, name), some in employers[:80]), ""]
    wages = [] if students else [(f"What {lower(g['name'])} earn, state by state", f"/salaries/{g['group']}") for g in groups[:1]]
    readme += ["## Before you apply", ""] + [f"- [{label}]({link(path)})" for label, path in [*wages, *me["guides"]]] + [
        f"- [New jobs by email]({link('/job-alerts')})",
        "- No real employer asks you to pay for a job, or to buy equipment with a check it sends you.", "",
        "## Other lists", "", *[f"- [{x['title'].split(', 2027')[0]}](https://github.com/{OWNER}/{x['repo']})" for k, x in LISTS.items() if k != kind],
        *[f"- [{label}](https://github.com/{OWNER}/{repo})" for label, repo in NURSING], "",
        "The same list as data: [data/jobs.json](data/jobs.json), free to reuse with credit (CC BY 4.0). Missing an employer, or is a job closed? Write to hello@carejobs.now.", "",
        "## Jobs", "", f"A few from every state: one of each employer, each kind of job in turn{', first the jobs whose page sends you on to that same job' if leads else ''}. [Each state's page](#by-state) has more.", ""]
    # As many from every state as the page has room for, the same number each: each kind of work in turn, an employer once, and
    # an agency's after the employers'.
    room = PAGE_CHARS - len("\n".join(readme)) - 200
    lead = {}
    for s in ordered:
        turns = [sorted(g["jobs"], key=lambda j: (not j["apply"], j["agency"])) for g in sorted(s["groups"], key=lambda g: (not any(j["apply"] for j in g["jobs"]), -g["open"]))]
        seen, once = set(), []
        for j in [t[i] for i in range(max(map(len, turns))) for t in turns if i < len(t)]:
            if j["employer_slug"] not in seen:
                seen.add(j["employer_slug"])
                once.append(j)
        lead[s["code"]] = once
    block = lambda s, n: [f"### {s['name']}", "", *rows(lead[s["code"]][:n]), ""]
    each = max((n for n in range(1, 25) if sum(len("\n".join(block(s, n))) + 1 for s in ordered) <= room), default=0)
    for s in ordered if each else []:
        readme += block(s, each)
    written["README.md"] = "\n".join(readme)
    if len(written["README.md"]) >= PAGE_CHARS:
        sys.exit(f"the front page is {len(written['README.md'])} characters")

    written["data/jobs.json"] = json.dumps({
        "source": "CareJobs.Now (https://carejobs.now)", "license": "CC BY 4.0", "updated": doc["read"], "note": note,
        "open_jobs_by_state": {s["name"]: {g["group"]: g["open"] for g in s["groups"]} for s in ordered},
        "jobs": [{k: v for k, v in {"title": j["title"], "employer": j["employer"], "kinds": j["groups"], "for": j.get("for"), "where": j["where"], "states": sorted(set(j["states"])), "pay": j["pay"],
                                    "specialty": (j.get("specialty") or {}).get("name"), "posted_on": j["posted"], "url": link(j["url"])}.items() if v is not None} for j in everyone],
    }, indent=1, ensure_ascii=False) + "\n"
    pages = f"https://{OWNER}.github.io/{me['repo']}/"
    written["data/pages.txt"] = "\n".join([pages] + sorted(pages + p[:-3] + ".html" for p in written if p.endswith(".md") and p != "README.md")) + "\n"

    for path, body in written.items():
        full = os.path.join(ROOT, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(body)
    # A page that no longer has enough jobs would show closed jobs as open.
    for folder in ("states", "cities", "employers", "jobs", "specialties"):
        full = os.path.join(ROOT, folder)
        for name in os.listdir(full) if os.path.isdir(full) else []:
            if name.endswith(".md") and f"{folder}/{name}" not in written:
                os.remove(os.path.join(full, name))
    big = max((len(b), p) for p, b in written.items() if p.endswith(".md"))
    print(f"{len(everyone)} jobs of {total}, {len(ordered)} states, {len(cities)} cities, {len(paged)} pages by kind, {len(employers)} employer pages, {len(specialties)} specialty pages, "
          f"{each} jobs a state on the front page of {len(written['README.md'])} characters; longest page {big[1]} {big[0]}")


if __name__ == "__main__":
    main()
