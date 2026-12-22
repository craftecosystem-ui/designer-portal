from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from app.services import dictation_consent


async def record_answers(artisan_id: str, answers: Sequence[Any], *, actor_id: str, client: Any) -> None:
    for answer in answers:
        await dictation_consent.record_artisan_consent(
            artisan_id,
            state=answer.state,
            actor_id=actor_id,
            basis=answer.basis,
            purpose=answer.purpose,
            client=client,
        )


async def create_with_answers(
    client: Any, data: dict[str, Any], answers: Sequence[Any] | None, *, actor_id: str, include: Any
) -> Any:
    if not answers:
        return await client.artisan.create(data=data, include=include)
    async with client.tx() as tx:
        created = await tx.artisan.create(data=data, include=include)
        await record_answers(created.id, answers, actor_id=actor_id, client=tx)
    return created
