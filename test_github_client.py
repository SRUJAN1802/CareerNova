
import json

from pathlib import Path

from utils.github_client import (
    parse_github_input,
    collect_github_projects
)


if __name__ == "__main__":

    print("=" * 60)
    print("PREPNPLACE - GITHUB CLIENT TEST")
    print("=" * 60)

    github_input = input(
        "Enter GitHub username or URL: "
    ).strip()

    parsed = parse_github_input(github_input)

    print("\nInput Type:", parsed["input_type"])
    print("Username:", parsed["username"])
    print("Repository:", parsed["repository"])

    result = collect_github_projects(
        github_input=github_input,
        max_repositories=5
    )

    print(
        "\nTotal Repositories:",
        result["total_repositories"]
    )

    for repository in result["repositories"]:

        print("\n" + "-" * 50)

        print("Project:", repository["name"])

        print("Description:", repository["description"])

        print("Languages:", repository["languages"])

        print("Topics:", repository["topics"])

        print("URL:", repository["repository_url"])

        print("README:", repository["readme"][:300])

    output_dir = Path("outputs")

    output_dir.mkdir(exist_ok=True)

    output_path = output_dir / "github_repositories.json"

    output_path.write_text(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print("\nSaved:", output_path)

    print("\nGITHUB CLIENT TEST COMPLETED")
