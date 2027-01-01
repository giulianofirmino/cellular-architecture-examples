from __future__ import annotations

from agentic.models import REASONING_MODEL, para_litellm

try:
    from crewai import Agent, Crew, Process, Task
    from crewai.tools import tool
except ImportError:
    from agentic._missing import Agent, Crew, Process, Task, tool


@tool("Sales per showtime")
def sales_per_showtime(movie: str) -> str:
    return "..."


# [book:ag_crew]
LLM = para_litellm(REASONING_MODEL)

analyst = Agent(llm=LLM, role="Audience analyst",
                 goal="Find out to whom the movie {movie} should be offered",
                 backstory="Knows Our Cinema's sales history and the profile of each market.",
                 tools=[sales_per_showtime])
scheduler = Agent(llm=LLM, role="Showtime scheduler",
                    goal="Propose screens and times for the premiere of {movie}",
                    backstory="Balances screen occupancy and cleaning time between showtimes.")
writer = Agent(llm=LLM, role="Writer", goal="Write the launch campaign for {movie}",
                backstory="Writes for the website and the app, in Our Cinema's tone.")

public = Task(description="Analyze the likely audience of {movie}.",
               expected_output="Three audience profiles, with the market and time for each.")
showtimes = Task(description="Propose the showtime grid for the premiere of {movie}.",
               expected_output="A table with cinema, screen, day and time.", context=[public])
campaign = Task(description="Write the launch campaign for {movie}.",
                expected_output="A text for the website and a notification for the app.",
                context=[public, showtimes])

launch = Crew(agents=[analyst, scheduler, writer], tasks=[public, showtimes, campaign],
                  process=Process.hierarchical,
                  manager_llm=LLM, planning=True)

def prepare_launch(movie: str) -> str:
    return launch.kickoff(inputs={"movie": movie}).raw
# [/book:ag_crew]
