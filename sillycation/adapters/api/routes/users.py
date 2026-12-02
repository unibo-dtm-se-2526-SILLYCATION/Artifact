"""Public FR-01 registration with a server-allocated identity."""

import logging
from typing import Annotated, Callable, Coroutine, Any

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import PlainTextResponse
from fastapi.routing import APIRoute

from sillycation.adapters.api.dependencies import (
    get_new_user_id,
    get_transactional_commands,
)
from sillycation.adapters.api.errors import credential_validation_response
from sillycation.adapters.api.mappers import registered_user_response
from sillycation.adapters.api.openapi import error_responses
from sillycation.adapters.api.schemas.requests import RegisterUserRequest
from sillycation.adapters.api.schemas.responses import RegisteredUserResponse
from sillycation.application.transactional import TransactionalCommands
from sillycation.domain.errors import SillycationError
from sillycation.domain.identifiers import UserId


logger = logging.getLogger(__name__)


class _RegistrationRoute(APIRoute):
    """Keep credentials and SQL details out of registration errors and logs.

    Duplicates are reported by RegisterUser, which checks identity, username
    and email inside the unit of work. Any other failure, including a database
    constraint error, is a technical failure and becomes a plain 500.
    """

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError as error:
                return credential_validation_response(error)
            except SillycationError:
                raise
            except Exception as error:
                logger.error("Registration failed (%s)", type(error).__name__)
                return PlainTextResponse(
                    "Internal Server Error",
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        return handle


router = APIRouter(prefix="/users", tags=["users"], route_class=_RegistrationRoute)


@router.post(
    "",
    response_model=RegisteredUserResponse,
    status_code=status.HTTP_201_CREATED,
    responses=error_responses(
        "duplicate", "invalid_data", protected=False, credentials=True
    ),
)
def register_user(
    body: RegisterUserRequest,
    commands: Annotated[TransactionalCommands, Depends(get_transactional_commands)],
    user_id: Annotated[UserId, Depends(get_new_user_id)],
) -> RegisteredUserResponse:
    return registered_user_response(
        commands.register_user(
            user_id=user_id,
            username=body.username,
            email=body.email,
            password=body.password.get_secret_value(),
        )
    )
