"""
SpaceX Conversational AI Agent - Main Entry Point

A conversational AI agent that answers questions about SpaceX using the SpaceX API.
Demonstrates agentic patterns, prompt design, tool usage, and thoughtful system design.

Features:
- 30+ tools covering ALL SpaceX API endpoints
- LangGraph-based agentic workflow
- Conversation memory and context management across multiple turns
- Rich console interface
"""

import os
import sys
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.theme import Theme
from rich.table import Table

# Custom theme
custom_theme = Theme({
    "info": "cyan",
    "warning": "yellow", 
    "error": "bold red",
    "success": "bold green",
    "user": "bold blue",
    "assistant": "bold magenta",
    "context": "dim cyan",
})

console = Console(theme=custom_theme)


def print_welcome():
    """Print welcome message."""
    welcome_text = """
# SpaceX Conversational AI Agent

Welcome! I'm your SpaceX assistant with access to comprehensive real-time data.

## Multi-Turn Conversation
I maintain context across our conversation! You can:
- Ask follow-up questions ("Tell me more about that rocket")
- Reference previous answers ("How does that compare to Falcon 9?")
- Build on earlier topics ("What about its payload capacity?")

## I can help you with:

**Launches** - Latest/next launch, search by year/rocket/launchpad
**Rockets** - Falcon 1, 9, Heavy, Starship specs & comparisons
**Spacecraft** - Dragon capsules, crew capacity
**Hardware** - Booster cores, landing statistics, reusability
**Locations** - Launch sites, landing pads, drone ships
**People** - Crew Dragon astronauts
**History** - SpaceX milestones
**Other** - Starlink stats, Roadster, company info

## Commands:
- **quit/exit**: End conversation
- **clear**: Clear conversation history (start fresh)
- **history**: Show conversation turn count
- **help**: Show this message

## Try a Multi-Turn Conversation:
1. "Tell me about Falcon 9"
2. "How does it compare to Falcon Heavy?"
3. "Which one has more launches?"
"""
    console.print(Panel(Markdown(welcome_text), title="SpaceX Agent", border_style="cyan"))


def print_help():
    """Print help."""
    help_text = """
## Commands
- **quit** / **exit**: End conversation
- **clear**: Clear conversation history and start fresh
- **history**: Show current conversation turn count
- **help**: Show this help

## Multi-Turn Context
The agent remembers your conversation! Try:
1. Ask about a topic: "Tell me about the Crew-5 mission"
2. Follow up: "Who were the astronauts on that mission?"
3. Continue: "What rocket was used?"

The agent will understand "that mission" refers to Crew-5!

## Tips
- Ask specific questions for better results
- All data comes from the live SpaceX API
- Use 'clear' to start a fresh conversation
"""
    console.print(Panel(Markdown(help_text), title="Help", border_style="yellow"))


def main():
    """Main entry point."""
    # Load environment
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        console.print(
            "[error]Error: OPENAI_API_KEY not found![/error]\n"
            "Create a .env file with:\n"
            "  OPENAI_API_KEY=your_key_here",
            style="error"
        )
        sys.exit(1)
    
    # Try LangGraph agent first, fall back to sync version
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    
    try:
        from src.agent.spacex_agent import SpaceXAgent
        agent = SpaceXAgent(api_key=api_key, model=model)
        agent_type = "LangGraph"
    except Exception as e:
        console.print(f"[warning]LangGraph not available ({e}), using standard agent[/warning]")
        from src.agent.spacex_agent import SpaceXAgentSync
        agent = SpaceXAgentSync(api_key=api_key, model=model)
        agent_type = "Standard"
    
    print_welcome()
    console.print(f"[info]Agent: {agent_type} with conversation memory[/info]")
    
    # Track conversation turns
    turn_count = 0
    
    # Main loop
    while True:
        try:
            console.print()
            
            # Show turn indicator
            if turn_count > 0:
                console.print(f"[context]Turn {turn_count + 1} (context maintained)[/context]")
            
            user_input = Prompt.ask("[user]You[/user]")
            
            if not user_input.strip():
                continue
            
            cmd = user_input.lower().strip()
            
            if cmd in ("quit", "exit"):
                console.print(f"\n[info]Conversation ended after {turn_count} turns. Goodbye![/info]")
                break
            
            if cmd == "clear":
                agent.clear_history()
                turn_count = 0
                console.print("[success]Conversation history cleared. Starting fresh![/success]")
                continue
            
            if cmd == "history":
                console.print(f"[info]Current conversation: {turn_count} turns[/info]")
                if hasattr(agent, 'conversation_history'):
                    console.print(f"[info]Messages in memory: {len(agent.conversation_history)}[/info]")
                continue
            
            if cmd == "help":
                print_help()
                continue
            
            # Process message
            with console.status("[cyan]Thinking...[/cyan]", spinner="dots"):
                response = agent.chat(user_input)
            
            turn_count += 1
            
            console.print()
            console.print(Panel(
                Markdown(response),
                title=f"[assistant]SpaceX Agent[/assistant] [dim](Turn {turn_count})[/dim]",
                border_style="magenta",
                padding=(1, 2)
            ))
            
        except KeyboardInterrupt:
            console.print("\n\n[info]Interrupted. Type 'quit' to exit.[/info]")
        except Exception as e:
            console.print(f"\n[error]Error: {str(e)}[/error]")
            console.print("[info]Please try again.[/info]")


if __name__ == "__main__":
    main()
