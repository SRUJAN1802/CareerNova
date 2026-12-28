
from crewai import Agent, Task, Crew, Process
from config import get_llm


# Initialize Gemini LLM
llm = get_llm()


# Create a test agent
career_agent = Agent(
    role="Placement Preparation Advisor",

    goal=(
        "Analyze student skills and identify "
        "placement preparation requirements."
    ),

    backstory=(
        "You are a career preparation specialist "
        "who analyzes student profiles, identifies "
        "skill gaps and recommends personalized "
        "placement preparation strategies."
    ),

    llm=llm,
    verbose=True,
    allow_delegation=False,
    max_iter=3
)


# Create a test task
career_task = Task(
    description="""
    Analyze the following fictional student profile:

    Education: B.Tech Artificial Intelligence
    Skills: Python, SQL, Machine Learning
    Project: E-commerce Recommendation System
    Target Role: Machine Learning Engineer

    Perform the following tasks:

    1. Identify existing skills.
    2. Identify potential skill gaps.
    3. Recommend technical preparation topics.
    4. Generate three project-based interview questions.
    5. Suggest a personalized preparation strategy.

    Do not assume proficiency solely from listed skills.
    """,

    expected_output=(
        "A structured placement preparation report "
        "containing existing skills, potential skill gaps, "
        "technical preparation topics, interview questions "
        "and preparation recommendations."
    ),

    agent=career_agent
)


# Initialize Crew
crew = Crew(
    agents=[career_agent],
    tasks=[career_task],
    process=Process.sequential,
    verbose=True,
    memory=False
)


# Execute Crew
if __name__ == "__main__":

    try:
        print("\nStarting CrewAI test...\n")

        result = crew.kickoff()

        print("\n" + "=" * 60)
        print("CREWAI EXECUTION SUCCESSFUL")
        print("=" * 60)

        print(result.raw)

    except Exception as error:
        print("\nCREWAI EXECUTION FAILED")
        print(type(error).__name__)
        print(error)
