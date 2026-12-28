import importlib
import py_compile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

passed = 0
failed = 0


def run_test(name, operation):

    global passed, failed

    try:
        operation()
        print(f"[PASS] {name}")
        passed += 1

    except Exception as error:
        print(f"[FAIL] {name}")
        print(f"       {type(error).__name__}: {error}")
        failed += 1


def check_python():

    if sys.version_info[:2] != (3, 12):
        raise RuntimeError(
            "Python 3.12 required. "
            f"Detected: {sys.version.split()[0]}"
        )


def check_dependencies():

    dependencies = [
        "streamlit",
        "crewai",
        "google.genai",
        "dotenv",
        "requests",
        "reportlab",
        "docx",
        "pydantic"
    ]

    for dependency in dependencies:

        run_test(
            f"Dependency: {dependency}",
            lambda name=dependency:
                importlib.import_module(name)
        )


def check_source_files():

    files = [ROOT / "app.py"]

    for folder in ["agents", "modules", "utils"]:

        directory = ROOT / folder

        if directory.exists():
            files.extend(directory.rglob("*.py"))

    files.extend(ROOT.glob("*database.py"))

    for file in sorted(set(files)):

        run_test(
            f"Syntax: {file.relative_to(ROOT)}",
            lambda path=file:
                py_compile.compile(
                    str(path),
                    doraise=True
                )
        )


def check_module_imports():

    modules = [
        "agents.resume_agent",
        "agents.roadmap_agent",
        "modules.career_module",
        "modules.optimizer_module",
        "modules.github_module",
        "modules.interview_module",
        "modules.resource_module",
        "modules.roadmap_module",
        "modules.progress_module",
        "modules.report_module",
        "utils.resume_parser",
        "utils.resume_scoring",
        "utils.pdf_generator"
    ]

    for module in modules:

        run_test(
            f"Module: {module}",
            lambda name=module:
                importlib.import_module(name)
        )


def initialize_database(module_name, function_name):

    module = importlib.import_module(module_name)

    initializer = getattr(module, function_name)

    initializer()


def check_databases():

    databases = [
        ("database", "init_db"),
        ("career_database", "init_career_db"),
        ("optimizer_database", "init_optimizer_db"),
        ("github_database", "init_github_db"),
        ("interview_database", "init_interview_db"),
        ("resource_database", "init_resource_db"),
        ("roadmap_database", "init_roadmap_db"),
        ("progress_database", "init_progress_db")
    ]

    for module_name, function_name in databases:

        run_test(
            f"Database: {module_name}",
            lambda m=module_name, f=function_name:
                initialize_database(m, f)
        )


def check_report_integration():

    from modules.report_module import render_pdf_reports

    if not callable(render_pdf_reports):
        raise TypeError(
            "render_pdf_reports is not callable."
        )


def main():

    print("=" * 65)
    print("PREPNPLACE - SYSTEM INTEGRATION TEST")
    print("=" * 65)

    run_test("Python Version", check_python)

    print("\nDEPENDENCY TESTING")
    check_dependencies()

    print("\nSOURCE CODE TESTING")
    check_source_files()

    print("\nMODULE IMPORT TESTING")
    check_module_imports()

    print("\nDATABASE TESTING")
    check_databases()

    print("\nREPORT INTEGRATION TESTING")

    run_test(
        "PDF Report Integration",
        check_report_integration
    )

    total = passed + failed

    success_rate = (
        passed / total * 100
        if total else 0
    )

    print("\n" + "=" * 65)
    print("FINAL TEST RESULTS")
    print("=" * 65)

    print(f"Total Tests  : {total}")
    print(f"Passed       : {passed}")
    print(f"Failed       : {failed}")
    print(f"Success Rate : {success_rate:.2f}%")

    if failed == 0:
        print("\nALL SYSTEM CHECKS PASSED")
    else:
        print("\nFIX FAILED CHECKS BEFORE CONTINUING")

    print("=" * 65)

    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()