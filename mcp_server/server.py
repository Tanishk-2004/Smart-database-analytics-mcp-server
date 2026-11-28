
from mcp.server import MCPServer

# Create our MCP server
mcp = MCPServer("Retail Analytics MCP Server")


@mcp.tool()
def hello_world() -> str:
    """A simple test tool to verify our MCP server."""
    return "Hello! Retail Analytics MCP Server is working."

if __name__ == "__main__":
    mcp.run()
