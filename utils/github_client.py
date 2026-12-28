
import re
import base64
import requests

from urllib.parse import urlparse, quote

GITHUB_API = "https://api.github.com"

HEADERS = {
    "Accept": "application/vnd.github+json"
}

MAX_README_LENGTH = 6000


def validate_username(username):

    username = username.strip()

    if not re.fullmatch(
        r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?",
        username
    ):
        raise ValueError("Invalid GitHub username.")

    return username


def validate_repository_name(name):

    name = name.strip()

    if name.endswith(".git"):
        name = name[:-4]

    if (
        not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", name)
        or name in [".", ".."]
    ):
        raise ValueError("Invalid repository name.")

    return name


def parse_github_input(github_input):

    github_input = github_input.strip()

    if not github_input:
        raise ValueError("Enter a GitHub username or URL.")

    if github_input.lower().startswith(
        ("github.com/", "www.github.com/")
    ):
        github_input = "https://" + github_input

    if "://" in github_input:

        parsed = urlparse(github_input)

        if (
            parsed.scheme not in ["http", "https"]
            or parsed.netloc.lower() not in [
                "github.com", "www.github.com"
            ]
        ):
            raise ValueError("Only GitHub URLs are supported.")

        parts = [
            part for part in parsed.path.split("/")
            if part
        ]

        if len(parts) not in [1, 2]:
            raise ValueError(
                "Enter a GitHub profile or repository root URL."
            )

        username = validate_username(parts[0])

        repository = (
            validate_repository_name(parts[1])
            if len(parts) == 2
            else None
        )

    else:

        username = validate_username(
            github_input.lstrip("@")
        )

        repository = None

    return {
        "input_type": "repository" if repository else "profile",
        "username": username,
        "repository": repository,
        "github_url": (
            f"https://github.com/{username}/{repository}"
            if repository
            else f"https://github.com/{username}"
        )
    }


def github_request(endpoint, params=None, allow_missing=False):

    try:

        response = requests.get(
            GITHUB_API + endpoint,
            headers=HEADERS,
            params=params,
            timeout=20
        )

    except requests.RequestException as error:

        raise RuntimeError(
            "Unable to connect to GitHub."
        ) from error

    if response.status_code == 404:

        if allow_missing:
            return None

        raise ValueError(
            "GitHub user or public repository not found."
        )

    if response.status_code in [403, 429]:

        raise RuntimeError(
            "GitHub API access restricted or rate limit reached."
        )

    if response.status_code != 200:

        raise RuntimeError(
            f"GitHub API error: {response.status_code}"
        )

    return response.json()


def format_repository(repo):

    return {
        "repository_id": repo["id"],
        "name": repo["name"],
        "full_name": repo["full_name"],
        "owner": repo["owner"]["login"],
        "description": repo.get("description") or "",
        "repository_url": repo["html_url"],
        "primary_language": repo.get("language"),
        "topics": repo.get("topics", []),
        "stars": repo.get("stargazers_count", 0),
        "forks": repo.get("forks_count", 0),
        "is_fork": repo.get("fork", False),
        "is_archived": repo.get("archived", False),
        "updated_at": repo.get("updated_at"),
        "default_branch": repo.get("default_branch")
    }


def fetch_single_repository(username, repository_name):

    username = validate_username(username)

    repository_name = quote(
        validate_repository_name(repository_name),
        safe=""
    )

    repo = github_request(
        f"/repos/{username}/{repository_name}"
    )

    if repo.get("private"):
        raise ValueError("Only public repositories are supported.")

    return format_repository(repo)


def fetch_repositories(
    username,
    max_repositories=10,
    include_forks=False
):

    username = validate_username(username)

    max_repositories = max(
        1, min(int(max_repositories), 20)
    )

    repositories = []

    for page in range(1, 6):

        data = github_request(
            f"/users/{username}/repos",
            params={
                "type": "owner",
                "sort": "updated",
                "direction": "desc",
                "per_page": 100,
                "page": page
            }
        )

        if not data:
            break

        for repo in data:

            if repo.get("private"):
                continue

            if repo.get("fork") and not include_forks:
                continue

            if repo.get("archived"):
                continue

            if repo.get("size", 0) == 0:
                continue

            repositories.append(
                format_repository(repo)
            )

            if len(repositories) >= max_repositories:
                return repositories

        if len(data) < 100:
            break

    return repositories


def fetch_readme(username, repository_name):

    username = validate_username(username)

    repository_name = quote(
        validate_repository_name(repository_name),
        safe=""
    )

    data = github_request(
        f"/repos/{username}/{repository_name}/readme",
        allow_missing=True
    )

    if not data or data.get("encoding") != "base64":
        return ""

    try:

        decoded = base64.b64decode(
            data.get("content", "")
        ).decode(
            "utf-8",
            errors="replace"
        )

    except (ValueError, TypeError):
        return ""

    return decoded[:MAX_README_LENGTH]


def fetch_languages(username, repository_name):

    username = validate_username(username)

    repository_name = quote(
        validate_repository_name(repository_name),
        safe=""
    )

    data = github_request(
        f"/repos/{username}/{repository_name}/languages",
        allow_missing=True
    )

    if not data:
        return {}

    total_bytes = sum(data.values())

    if total_bytes == 0:
        return {}

    return {
        language: round(size / total_bytes * 100, 2)
        for language, size in data.items()
    }


def enrich_repository(username, repository):

    result = dict(repository)

    owner = repository.get("owner", username)

    result["readme"] = fetch_readme(
        owner,
        repository["name"]
    )

    result["languages"] = fetch_languages(
        owner,
        repository["name"]
    )

    result["has_readme"] = bool(
        result["readme"].strip()
    )

    return result


def collect_github_projects(
    username=None,
    max_repositories=10,
    include_forks=False,
    *,
    github_input=None
):

    source = (
        github_input
        if github_input is not None
        else username
    )

    if not source:
        raise ValueError("Enter a GitHub username or URL.")

    parsed = parse_github_input(source)

    owner = parsed["username"]

    if parsed["input_type"] == "repository":

        repositories = [
            fetch_single_repository(
                owner,
                parsed["repository"]
            )
        ]

    else:

        repositories = fetch_repositories(
            username=owner,
            max_repositories=max_repositories,
            include_forks=include_forks
        )

    enriched = []

    for index, repository in enumerate(
        repositories, start=1
    ):

        print(
            f"Collecting {index}/{len(repositories)}: "
            f"{repository['name']}"
        )

        enriched.append(
            enrich_repository(owner, repository)
        )

    return {
        "input_type": parsed["input_type"],
        "username": owner,
        "github_url": parsed["github_url"],
        "selected_repository": parsed["repository"],
        "total_repositories": len(enriched),
        "repositories": enriched
    }
