"""
Notes:
- Fetch uses httpx + BeautifulSoup + html2text to produce approximate Markdown.
- All tool functions return a dict with {id, name, url, markdown} so clients can display or cache.
"""

from dataclasses import dataclass
from typing import Optional
from urllib.parse import urljoin, urlparse, parse_qs
import re

from mcp.server.fastmcp import FastMCP, Context


# ---------- Department catalog ----------
@dataclass(frozen=True)
class Department:
    id: int
    slug: str
    name: str
    url: str


DEPARTMENTS: dict[str, Department] = {
    # key by a short code for internal use
    "civil": Department(1, "civil", "Civil Engineering", "https://jntuhceh.ac.in/viewdept/1"),
    "eee": Department(2, "eee", "Electrical and Electronics Engineering", "https://jntuhceh.ac.in/viewdept/2"),
    "mech": Department(3, "mech", "Department of Mechanical Engineering", "https://jntuhceh.ac.in/viewdept/3"),
    "ece": Department(4, "ece", "Department of Electronics and Communication Engineering", "https://jntuhceh.ac.in/viewdept/4"),
    "cse": Department(5, "cse", "Department of Computer Science and Engineering", "https://jntuhceh.ac.in/viewdept/5"),
    "meta": Department(6, "meta", "Department of Metallurgical Engineering", "https://jntuhceh.ac.in/viewdept/6"),
    "chem": Department(7, "chem", "Department of Chemical Engineering", "https://jntuhceh.ac.in/viewdept/7"),
    "math": Department(8, "math", "Department of Mathematics", "https://jntuhceh.ac.in/viewdept/8"),
    "physics": Department(9, "physics", "Department of Physics", "https://jntuhceh.ac.in/viewdept/9"),
    "chemistry": Department(10, "chemistry", "Department of Chemistry", "https://jntuhceh.ac.in/viewdept/10"),
    "cte": Department(12, "cte", "Center for Transp. Engineering", "https://jntuhceh.ac.in/viewdept/12"),
    "hss": Department(13, "hss", "Department of Humanities and Social Sciences", "https://jntuhceh.ac.in/viewdept/13"),
    "energy": Department(16, "energy", "Centre for Energy Studies", "https://jntuhceh.ac.in/viewdept/16"),
}


# ---------- Crawler helper ----------
async def fetch_markdown_fallback(url: str) -> str:
    import httpx
    from bs4 import BeautifulSoup  # type: ignore
    import html2text  # type: ignore

    async with httpx.AsyncClient(follow_redirects=True, timeout=30) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        h = html2text.HTML2Text()
        h.ignore_links = False
        h.ignore_images = True
        h.body_width = 0
        markdown = h.handle(str(soup))
        return markdown.strip() if markdown else ""


async def fetch_department_markdown(url: str, ctx: Optional[Context] = None) -> str:
    if ctx:
        await ctx.info(f"Fetching: {url}")
        await ctx.report_progress(progress=0, total=100)
    try:
        md = await fetch_markdown_fallback(url)
        if ctx:
            await ctx.report_progress(progress=90, total=100)
        return md if md is not None else ""
    except Exception:
        return ""
    finally:
        if ctx:
            await ctx.report_progress(progress=100, total=100)


# ---------- URL builders ----------
BASE = "https://jntuhceh.ac.in"


def build_about_url(dept: Department) -> str:
    return f"{BASE}/viewdept/{dept.id}/dept"


def build_hod_url(dept: Department) -> str:
    # Observed pattern keeps '/dept/3' constant for UCEH
    return f"{BASE}/hod_details/{dept.id}/dept/3"


def build_faculty_url(dept: Department) -> str:
    # Observed pattern keeps '/dept/3' constant for UCEH
    return f"{BASE}/faculty/{dept.id}/dept/3"


def build_facilities_overview_url() -> str:
    # Facilities count/list across departments
    return f"{BASE}/facilitie/3/dept"


def build_history_url() -> str:
    return f"{BASE}/history"


def build_awards_honours_url() -> str:
    return f"{BASE}/awards_honours"


# Additional general page URL builders
def build_students_club_url() -> str:
    return f"{BASE}/studentsclub"


def build_student_scholarships_url() -> str:
    return f"{BASE}/student_scholarships"


def build_governing_council_url() -> str:
    return f"{BASE}/governingcouncil"


def build_principal_url() -> str:
    return f"{BASE}/principal"


def build_vice_principal_url() -> str:
    return f"{BASE}/vice_principal"


def build_academic_council_url() -> str:
    return f"{BASE}/academic_council"


def build_non_teaching_staff_url() -> str:
    return f"{BASE}/nonteachingstaff"


def build_library_url() -> str:
    return f"{BASE}/library"


def build_build_area_url() -> str:
    return f"{BASE}/buildarea"


def build_physical_education_url() -> str:
    return f"{BASE}/physical_education"


def build_nss_url() -> str:
    return f"{BASE}/national_service_scheme"


# ---------- Campus map: buildings catalog ----------
@dataclass(frozen=True)
class Building:
    id: int
    slug: str
    name: str
    description: str
    url: str


def _parse_lat_lon_from_maps(url: str) -> tuple[Optional[float], Optional[float]]:
    try:
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        q_vals = query.get("q", [])
        if not q_vals:
            return None, None
        coord = q_vals[0].split(",")
        if len(coord) >= 2:
            lat = float(coord[0].strip())
            lon = float(coord[1].strip())
            return lat, lon
        return None, None
    except Exception:
        return None, None


BUILDINGS: dict[str, Building] = {
    "cse": Building(
        1001,
        "cse",
        "Computer Science Department (CSE)",
        "This is Our Department",
        "https://maps.google.com/?q=17.493151222175904,78.39227845034713",
    ),
    "auditorium": Building(
        1002,
        "auditorium",
        "Auditorium",
        "This is an Auditorium",
        "https://maps.google.com/?q=17.491934965193217,78.39155620052485",
    ),
    "crc": Building(
        1003,
        "crc",
        "Classroom Complex (CRC)",
        "This is a classroom for all first-year students",
        "https://maps.google.com/?q=17.493072520469138,78.39123143495418",
    ),
    "civil": Building(
        1004,
        "civil",
        "Civil Department",
        "This is Civil Department",
        "https://maps.google.com/?q=17.494827055645057,78.39035603931258",
    ),
    "mechanical": Building(
        1005,
        "mechanical",
        "Mechanical Department",
        "This is Mechanical Department",
        "https://maps.google.com/?q=17.49444038944259,78.39116207230877",
    ),
    "ece": Building(
        1006,
        "ece",
        "Electrical and Electronics Communication Department (ECE)",
        "This is ECE Department",
        "https://maps.google.com/?q=17.493648919184682,78.39239755800763",
    ),
    "sit": Building(
        1007,
        "sit",
        "School of Information Technology (SIT)",
        "This is School of Information Technology",
        "https://maps.google.com/?q=17.494645205773796,78.39221232141526",
    ),
    "library": Building(
        1008,
        "library",
        "Library",
        "This is Library",
        "https://maps.google.com/?q=17.49548793324025,78.39137668305989",
    ),
    "administration": Building(
        1009,
        "administration",
        "Administration Department",
        "This is Administration Department",
        "https://maps.google.com/?q=17.49643943695675,78.39245290193816",
    ),
    "metallurgy": Building(
        1010,
        "metallurgy",
        "Metallurgy Department",
        "This is Metallurgy Department",
        "https://maps.google.com/?q=17.495842240036183,78.39173944110695",
    ),
    "examination_branch": Building(
        1011,
        "examination_branch",
        "Examination Branch",
        "This is Examination Branch",
        "https://maps.google.com/?q=17.495982456319314,78.39220224592374",
    ),
    "ugc": Building(
        1012,
        "ugc",
        "UGC",
        "This is UGC",
        "https://maps.google.com/?q=17.495804488013018,78.39331284907593",
    ),
    "eee": Building(
        1013,
        "eee",
        "EEE Department",
        "This is EEE Department",
        "https://maps.google.com/?q=17.495147437680277,78.39117747987686",
    ),
    "jhub": Building(
        1014,
        "jhub",
        "JHUB",
        "This is JHUB",
        "https://maps.google.com/?q=17.4936196040711,78.3931051692599",
    ),
    "gowthami_boys_hostel": Building(
        1015,
        "gowthami_boys_hostel",
        "Gowthami Boys Hostel",
        "This is Gowthami Boys Hostel",
        "https://maps.google.com/?q=17.49175821828631,78.38850247961263",
    ),
    "manjeera_boys_hostel": Building(
        1016,
        "manjeera_boys_hostel",
        "Manjeera Boys Hostel",
        "This is Manjeera Boys Hostel",
        "https://maps.google.com/?q=17.491196318907352,78.38820862861242",
    ),
    "kinnera_boys_hostel": Building(
        1017,
        "kinnera_boys_hostel",
        "Kinnera Boys Hostel",
        "This is Kinnera Boys Hostel",
        "https://maps.google.com/?q=17.490371114696714,78.38841395108149",
    ),
    "international_students_hostel": Building(
        1018,
        "international_students_hostel",
        "International Students Hostel",
        "This is International Students Hostel",
        "https://maps.google.com/?q=17.490179068812814,78.38926053297001",
    ),
    "rsq2_hostel": Building(
        1019,
        "rsq2_hostel",
        "RSQ2 Hostel",
        "This is RSQ2 Hostel",
        "https://maps.google.com/?q=17.48988646114701,78.38966029073153",
    ),
}


# ---------- Parsers ----------
def parse_hod_details(html: str, page_url: str) -> dict:
    from bs4 import BeautifulSoup  # type: ignore

    soup = BeautifulSoup(html, "html.parser")
    # Initialize fields
    name = ""
    designation = ""
    email = ""
    phone = ""
    photo_url = ""

    # Try common name containers first
    for selector in [
        "h1", "h2", "h3", "h4", "div.hod-name", "div.profile-name", "strong",
    ]:
        el = soup.select_one(selector)
        if el and el.get_text(strip=True):
            name = el.get_text(strip=True)
            break

    # Try to infer designation
    for selector in [
        "div.designation", "span.designation", "small", "p", "li",
    ]:
        candidates = soup.select(selector)
        for el in candidates:
            text = el.get_text(" ", strip=True)
            if not text:
                continue
            if any(key in text.lower() for key in ["head of the department", "hod", "professor"]):
                designation = text
                break
        if designation:
            break

    # Photo
    img = soup.select_one("img")
    if img and img.get("src"):
        photo_url = urljoin(page_url, img["src"])  # normalize relative URLs

    # Email and phone using regex across the whole document text
    full_text = soup.get_text("\n", strip=True)
    email_match = re.search(r"[\w\.\-+]+@[\w\.-]+", full_text)
    if email_match:
        email = email_match.group(0)
    phone_match = re.search(r"(?:(?:\+\d{1,3}[\s-]?)?(?:\d[\s-]?){7,}\d)", full_text)
    if phone_match:
        phone = phone_match.group(0).strip()

    return {
        "name": name,
        "designation": designation,
        "email": email,
        "phone": phone,
        "photo_url": photo_url,
    }


def parse_faculty_list(html: str, page_url: str) -> list[dict]:
    from bs4 import BeautifulSoup  # type: ignore

    soup = BeautifulSoup(html, "html.parser")
    results: list[dict] = []

    # Heuristics: look for card-like or table-like structures
    cards = soup.select(
        ",".join(
            [
                "div.card",
                "div.team",
                "div.faculty",
                "div.col-*, div[class*='col-']",
                "div.profile",
                "li",
                "tr",
            ]
        )
    )

    def extract_from_element(el) -> Optional[dict]:
        # Image
        img = el.select_one("img")
        photo_url = urljoin(page_url, img["src"]) if img and img.get("src") else ""

        # Name candidates
        name_el = None
        for sel in ["h3", "h4", "h5", "strong", "a", "span.name", "div.name"]:
            cand = el.select_one(sel)
            if cand and cand.get_text(strip=True):
                name_el = cand
                break
        name_text = name_el.get_text(strip=True) if name_el else ""

        # Designation candidates
        designation_el = None
        for sel in [
            "span.designation",
            "small",
            "div.designation",
            "p",
            "td",
        ]:
            cand = el.select_one(sel)
            if cand and cand.get_text(strip=True):
                designation_el = cand
                break
        designation_text = designation_el.get_text(" ", strip=True) if designation_el else ""

        # If the element is a table row, fallback to cell heuristics
        if el.name == "tr" and not name_text:
            cells = el.select("td, th")
            if cells:
                # heuristic: first text-like cell as name, next as designation
                name_text = cells[0].get_text(" ", strip=True)
                if len(cells) > 1:
                    designation_text = cells[1].get_text(" ", strip=True)
                # image in any cell
                if not photo_url:
                    img2 = el.select_one("img")
                    if img2 and img2.get("src"):
                        photo_url = urljoin(page_url, img2["src"])

        # Basic validity
        if not (name_text or photo_url or designation_text):
            return None

        return {
            "name": name_text,
            "designation": designation_text,
            "photo_url": photo_url,
        }

    for el in cards:
        item = extract_from_element(el)
        if item:
            results.append(item)

    # De-duplicate by name + designation if present
    seen = set()
    unique: list[dict] = []
    for f in results:
        key = (f.get("name", ""), f.get("designation", ""))
        if key in seen:
            continue
        seen.add(key)
        unique.append(f)
    return unique


# ---------- FastMCP server & tools ----------
mcp = FastMCP(name="JNTUH Departments Server")


async def _dept_tool(dept_key: str, ctx: Context) -> dict:
    dept = DEPARTMENTS[dept_key]
    md = await fetch_department_markdown(dept.url, ctx)
    return {
        "id": dept.id,
        "name": dept.name,
        "url": dept.url,
        "markdown": md or "",
    }


async def _dept_about_tool(dept_key: str, ctx: Context) -> dict:
    dept = DEPARTMENTS[dept_key]
    url = build_about_url(dept)
    if ctx:
        await ctx.info(f"About URL: {url}")
    md = await fetch_department_markdown(url, ctx)
    return {
        "id": dept.id,
        "name": dept.name,
        "url": url,
        "markdown": md or "",
    }


async def _dept_hod_tool(dept_key: str, ctx: Context) -> dict:
    dept = DEPARTMENTS[dept_key]
    url = build_hod_url(dept)
    if ctx:
        await ctx.info(f"HOD URL: {url}")
    # fetch raw HTML instead of markdown for richer parsing
    import httpx
    async with httpx.AsyncClient(follow_redirects=True, timeout=30) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        html = resp.text
    data = parse_hod_details(html, url)
    return {
        "id": dept.id,
        "name": dept.name,
        "url": url,
        "hod": data,
    }


async def _dept_faculty_tool(dept_key: str, ctx: Context) -> dict:
    dept = DEPARTMENTS[dept_key]
    url = build_faculty_url(dept)
    if ctx:
        await ctx.info(f"Faculty URL: {url}")
    import httpx
    async with httpx.AsyncClient(follow_redirects=True, timeout=30) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        html = resp.text
    faculty = parse_faculty_list(html, url)
    return {
        "id": dept.id,
        "name": dept.name,
        "url": url,
        "faculty": faculty,
    }


async def _facilities_overview_tool(ctx: Context) -> dict:
    url = build_facilities_overview_url()
    if ctx:
        await ctx.info(f"Facilities URL: {url}")
    md = await fetch_department_markdown(url, ctx)
    return {
        "name": "Facilities (All Departments)",
        "url": url,
        "markdown": md or "",
    }


async def _history_tool(ctx: Context) -> dict:
    url = build_history_url()
    if ctx:
        await ctx.info(f"History URL: {url}")
    md = await fetch_department_markdown(url, ctx)
    return {
        "name": "About JNTUH College (History)",
        "url": url,
        "markdown": md or "",
    }


async def _awards_honours_tool(ctx: Context) -> dict:
    url = build_awards_honours_url()
    if ctx:
        await ctx.info(f"Awards & Honours URL: {url}")
    md = await fetch_department_markdown(url, ctx)
    return {
        "name": "Awards & Honours",
        "url": url,
        "markdown": md or "",
    }


async def _building_by_key_tool(building_key: str, ctx: Context) -> dict:
    b = BUILDINGS[building_key]
    lat, lon = _parse_lat_lon_from_maps(b.url)
    return {
        "id": b.id,
        "slug": b.slug,
        "name": b.name,
        "description": b.description,
        "url": b.url,
        "latitude": lat,
        "longitude": lon,
    }


# Generic page fetch helpers
async def _markdown_page_tool(name: str, url: str, ctx: Context) -> dict:
    if ctx:
        await ctx.info(f"Fetching: {name} -> {url}")
    md = await fetch_department_markdown(url, ctx)
    return {"name": name, "url": url, "markdown": md or ""}


@mcp.tool()
async def department_civil_engineering(ctx: Context) -> dict:
    return await _dept_tool("civil", ctx)


@mcp.tool()
async def department_electrical_and_electronics_engineering(ctx: Context) -> dict:
    return await _dept_tool("eee", ctx)


@mcp.tool()
async def department_mechanical_engineering(ctx: Context) -> dict:
    return await _dept_tool("mech", ctx)


@mcp.tool()
async def department_electronics_and_communication_engineering(ctx: Context) -> dict:
    return await _dept_tool("ece", ctx)


@mcp.tool()
async def department_computer_science(ctx: Context) -> dict:
    return await _dept_tool("cse", ctx)


@mcp.tool()
async def department_metallurgical_engineering(ctx: Context) -> dict:
    return await _dept_tool("meta", ctx)


@mcp.tool()
async def department_chemical_engineering(ctx: Context) -> dict:
    return await _dept_tool("chem", ctx)


@mcp.tool()
async def department_mathematics(ctx: Context) -> dict:
    return await _dept_tool("math", ctx)


@mcp.tool()
async def department_physics(ctx: Context) -> dict:
    return await _dept_tool("physics", ctx)


@mcp.tool()
async def department_chemistry(ctx: Context) -> dict:
    return await _dept_tool("chemistry", ctx)


@mcp.tool()
async def center_for_transportation_engineering(ctx: Context) -> dict:
    return await _dept_tool("cte", ctx)


@mcp.tool()
async def department_humanities_and_social_sciences(ctx: Context) -> dict:
    return await _dept_tool("hss", ctx)


@mcp.tool()
async def centre_for_energy_studies(ctx: Context) -> dict:
    return await _dept_tool("energy", ctx)


@mcp.tool()
async def department_by_id(id: int, ctx: Context) -> dict:
    for key, d in DEPARTMENTS.items():
        if d.id == id:
            return await _dept_tool(key, ctx)
    raise ValueError(f"Unknown department id: {id}")


# ---------- About tools ----------
@mcp.tool()
async def department_about_by_id(id: int, ctx: Context) -> dict:
    for key, d in DEPARTMENTS.items():
        if d.id == id:
            return await _dept_about_tool(key, ctx)
    raise ValueError(f"Unknown department id: {id}")


@mcp.tool()
async def department_about_civil(ctx: Context) -> dict:
    return await _dept_about_tool("civil", ctx)


@mcp.tool()
async def department_about_mechanical(ctx: Context) -> dict:
    return await _dept_about_tool("mech", ctx)


@mcp.tool()
async def department_about_electrical(ctx: Context) -> dict:
    return await _dept_about_tool("eee", ctx)


@mcp.tool()
async def department_about_electronics(ctx: Context) -> dict:
    return await _dept_about_tool("ece", ctx)


@mcp.tool()
async def department_about_cse(ctx: Context) -> dict:
    return await _dept_about_tool("cse", ctx)


@mcp.tool()
async def department_about_metallurgical(ctx: Context) -> dict:
    return await _dept_about_tool("meta", ctx)


@mcp.tool()
async def department_about_chemical(ctx: Context) -> dict:
    return await _dept_about_tool("chem", ctx)


@mcp.tool()
async def department_about_mathematics(ctx: Context) -> dict:
    return await _dept_about_tool("math", ctx)


@mcp.tool()
async def department_about_physics(ctx: Context) -> dict:
    return await _dept_about_tool("physics", ctx)


@mcp.tool()
async def department_about_chemistry(ctx: Context) -> dict:
    return await _dept_about_tool("chemistry", ctx)


@mcp.tool()
async def department_about_cte(ctx: Context) -> dict:
    return await _dept_about_tool("cte", ctx)


@mcp.tool()
async def department_about_hss(ctx: Context) -> dict:
    return await _dept_about_tool("hss", ctx)


@mcp.tool()
async def department_about_energy(ctx: Context) -> dict:
    return await _dept_about_tool("energy", ctx)


# ---------- HOD tools ----------
@mcp.tool()
async def hod_by_id(id: int, ctx: Context) -> dict:
    for key, d in DEPARTMENTS.items():
        if d.id == id:
            return await _dept_hod_tool(key, ctx)
    raise ValueError(f"Unknown department id: {id}")


@mcp.tool()
async def hod_civil(ctx: Context) -> dict:
    return await _dept_hod_tool("civil", ctx)


@mcp.tool()
async def hod_mechanical(ctx: Context) -> dict:
    return await _dept_hod_tool("mech", ctx)


@mcp.tool()
async def hod_electrical(ctx: Context) -> dict:
    return await _dept_hod_tool("eee", ctx)


@mcp.tool()
async def hod_electronics(ctx: Context) -> dict:
    return await _dept_hod_tool("ece", ctx)


@mcp.tool()
async def hod_cse(ctx: Context) -> dict:
    return await _dept_hod_tool("cse", ctx)


@mcp.tool()
async def hod_metallurgical(ctx: Context) -> dict:
    return await _dept_hod_tool("meta", ctx)


@mcp.tool()
async def hod_chemical(ctx: Context) -> dict:
    return await _dept_hod_tool("chem", ctx)


@mcp.tool()
async def hod_mathematics(ctx: Context) -> dict:
    return await _dept_hod_tool("math", ctx)


@mcp.tool()
async def hod_physics(ctx: Context) -> dict:
    return await _dept_hod_tool("physics", ctx)


@mcp.tool()
async def hod_chemistry(ctx: Context) -> dict:
    return await _dept_hod_tool("chemistry", ctx)


@mcp.tool()
async def hod_cte(ctx: Context) -> dict:
    return await _dept_hod_tool("cte", ctx)


@mcp.tool()
async def hod_hss(ctx: Context) -> dict:
    return await _dept_hod_tool("hss", ctx)


@mcp.tool()
async def hod_energy(ctx: Context) -> dict:
    return await _dept_hod_tool("energy", ctx)


# ---------- Faculty tools ----------
@mcp.tool()
async def faculty_by_id(id: int, ctx: Context) -> dict:
    for key, d in DEPARTMENTS.items():
        if d.id == id:
            return await _dept_faculty_tool(key, ctx)
    raise ValueError(f"Unknown department id: {id}")


@mcp.tool()
async def faculty_civil(ctx: Context) -> dict:
    return await _dept_faculty_tool("civil", ctx)


@mcp.tool()
async def faculty_mechanical(ctx: Context) -> dict:
    return await _dept_faculty_tool("mech", ctx)


@mcp.tool()
async def faculty_electrical(ctx: Context) -> dict:
    return await _dept_faculty_tool("eee", ctx)


@mcp.tool()
async def faculty_electronics(ctx: Context) -> dict:
    return await _dept_faculty_tool("ece", ctx)


@mcp.tool()
async def faculty_cse(ctx: Context) -> dict:
    return await _dept_faculty_tool("cse", ctx)


@mcp.tool()
async def faculty_metallurgical(ctx: Context) -> dict:
    return await _dept_faculty_tool("meta", ctx)


@mcp.tool()
async def faculty_chemical(ctx: Context) -> dict:
    return await _dept_faculty_tool("chem", ctx)


@mcp.tool()
async def faculty_mathematics(ctx: Context) -> dict:
    return await _dept_faculty_tool("math", ctx)


@mcp.tool()
async def faculty_physics(ctx: Context) -> dict:
    return await _dept_faculty_tool("physics", ctx)


@mcp.tool()
async def faculty_chemistry(ctx: Context) -> dict:
    return await _dept_faculty_tool("chemistry", ctx)


@mcp.tool()
async def faculty_cte(ctx: Context) -> dict:
    return await _dept_faculty_tool("cte", ctx)


@mcp.tool()
async def faculty_hss(ctx: Context) -> dict:
    return await _dept_faculty_tool("hss", ctx)


@mcp.tool()
async def faculty_energy(ctx: Context) -> dict:
    return await _dept_faculty_tool("energy", ctx)


# ---------- Facilities / History / Awards tools ----------
@mcp.tool()
async def facilities_overview(ctx: Context) -> dict:
    return await _facilities_overview_tool(ctx)


@mcp.tool()
async def jntuh_history(ctx: Context) -> dict:
    return await _history_tool(ctx)


@mcp.tool()
async def jntuh_awards_and_honours(ctx: Context) -> dict:
    return await _awards_honours_tool(ctx)


# ---------- Building map tools ----------
@mcp.tool()
async def building_by_id(id: int, ctx: Context) -> dict:
    for key, b in BUILDINGS.items():
        if b.id == id:
            return await _building_by_key_tool(key, ctx)
    raise ValueError(f"Unknown building id: {id}")


@mcp.tool()
async def building_by_slug(slug: str, ctx: Context) -> dict:
    if slug not in BUILDINGS:
        raise ValueError(f"Unknown building slug: {slug}")
    return await _building_by_key_tool(slug, ctx)


@mcp.tool()
async def building_list(ctx: Context) -> dict:
    items = []
    for key in BUILDINGS:
        items.append(await _building_by_key_tool(key, ctx))
    return {"buildings": items}


# ---------- General pages tools ----------
@mcp.tool()
async def students_club(ctx: Context) -> dict:
    return await _markdown_page_tool("Students Club", build_students_club_url(), ctx)


@mcp.tool()
async def student_scholarships(ctx: Context) -> dict:
    return await _markdown_page_tool("Student Scholarships", build_student_scholarships_url(), ctx)


@mcp.tool()
async def governing_council(ctx: Context) -> dict:
    return await _markdown_page_tool("Governing Council", build_governing_council_url(), ctx)


@mcp.tool()
async def current_principal(ctx: Context) -> dict:
    return await _markdown_page_tool("Principal", build_principal_url(), ctx)


@mcp.tool()
async def current_vice_principal(ctx: Context) -> dict:
    return await _markdown_page_tool("Vice Principal", build_vice_principal_url(), ctx)


@mcp.tool()
async def academic_council(ctx: Context) -> dict:
    return await _markdown_page_tool("Academic Council", build_academic_council_url(), ctx)


@mcp.tool()
async def non_teaching_staff(ctx: Context) -> dict:
    return await _markdown_page_tool("Non-Teaching Staff", build_non_teaching_staff_url(), ctx)


@mcp.tool()
async def library_overview(ctx: Context) -> dict:
    return await _markdown_page_tool("Library", build_library_url(), ctx)


@mcp.tool()
async def built_area(ctx: Context) -> dict:
    return await _markdown_page_tool("Built Area", build_build_area_url(), ctx)


@mcp.tool()
async def physical_education(ctx: Context) -> dict:
    return await _markdown_page_tool("Physical Education", build_physical_education_url(), ctx)


@mcp.tool()
async def national_service_scheme(ctx: Context) -> dict:
    return await _markdown_page_tool("National Service Scheme", build_nss_url(), ctx)


if __name__ == "__main__":
    # stdio üzerinden MCP mesajlaşmasını başlat
    mcp.run(transport="stdio")
