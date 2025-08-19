"""
Notes:
- Fetch uses httpx + BeautifulSoup + html2text to produce approximate Markdown.
- All tool functions return a dict with {id, name, url, markdown} so clients can display or cache.
"""

from dataclasses import dataclass
from typing import Optional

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


if __name__ == "__main__":
    # stdio üzerinden MCP mesajlaşmasını başlat
    mcp.run(transport="stdio")
