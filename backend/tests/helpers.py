from httpx import Response

from app.core.exception_handlers import ProblemDetails


def user_payload(
    email: str = "john@example.com",
    password: str = "Password123!",
    first_name: str = "John",
    last_name: str = "Doe",
) -> dict:
    return {
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "password": password,
    }


def assert_problem_details(
    response: Response,
    *,
    status_code: int,
    title: str | None = None,
    detail: str | None = None,
    instance: str | None = None,
    has_invalid_params: bool | None = None,
) -> ProblemDetails:
    assert response.status_code == status_code
    assert response.headers["content-type"].startswith("application/problem+json")
    if status_code == 401:
        assert response.headers.get("www-authenticate") == "Bearer"

    problem = ProblemDetails.model_validate(response.json())
    assert problem.type == "about:blank"
    assert problem.status == status_code
    if title is not None:
        assert problem.title == title
    if detail is not None:
        assert problem.detail == detail
    if instance is not None:
        assert problem.instance == instance
    if has_invalid_params is True:
        assert problem.invalid_params and len(problem.invalid_params) > 0
        for param in problem.invalid_params:
            assert "name" in param and "reason" in param
    elif has_invalid_params is False:
        assert problem.invalid_params is None
    return problem
