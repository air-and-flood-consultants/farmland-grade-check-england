"""An MCP server, so an AI assistant can ask the same questions: farmland-grade-mcp"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import __version__, tool

server = MCPServer(
    "farmland-grade-check-england",
    version=__version__,
    instructions="How likely a detailed soil survey is to find best and most versatile farmland (grade 1, 2 or 3a) on a site in England, from what about 4,000 surveys of 1988 to 1999 found where two national maps said the same. "
    "Never call the answer the grade of a field or site, and never say that a survey is not needed. Give the counts of the 150 most alike surveys and the range with the expected share. If 'already_surveyed' is not empty, say that first. "
    "Pass on every line of 'read_this'. The size of the site and its place must come from the user. Never guess them.",
)


def _ask(question, *args) -> dict:
    """Pass the reason on, so the assistant can put it right instead of guessing."""
    try:
        return question(*args)
    except tool.CannotAnswer as e:
        raise ToolError(str(e)) from e


@server.tool()
def check_site(where: str | None = None, hectares: float | None = None, boundary_geojson: str | None = None) -> dict:
    """The chance that a soil survey of a site in England would find grade 3a or better. Give ``where`` (a full postcode, "latitude, longitude" or "easting, northing") with ``hectares``, or the site's outline as GeoJSON text."""
    return _ask(tool.check, where, hectares, boundary_geojson)


@server.tool()
def compare_sites(sites: list[dict]) -> dict:
    """Several sites, the least likely to be best farmland first. Each is {"name", "where", "hectares"} or {"name", "boundary"} with GeoJSON."""
    return _ask(tool.compare, sites)


@server.tool()
def county_table(county: str) -> dict:
    """Where Defra's new map says a grade, how often surveys found 3a or better, in one of 47 counties of England, such as "Kent", or in "England"."""
    return _ask(tool.county, county)


def main():
    server.run()


if __name__ == "__main__":
    main()
