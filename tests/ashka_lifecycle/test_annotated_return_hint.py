from collections.abc import AsyncIterator, Iterator
from typing import Annotated

from ashka_lifecycle import AshkaScope, provide

import pytest
from dishka import (
    BaseScope,
    FromComponent,
    Provider,
    Scope,
    make_async_container,
    make_container,
)
from dishka.exceptions import NoFactoryError


class MethodDep: ...


class StaticDep: ...


class ClassMethodDep: ...


class GeneratorDep: ...


class DefaultCompDep: ...


@pytest.mark.parametrize("scope", [Scope.APP, AshkaScope.BOOTSTRAP])
def test_annotated_from_component_sync(scope: BaseScope):
    events: list[str] = []

    class AnnotatedProvider(Provider):
        @provide(scope=scope)
        def get_method(self) -> Annotated[MethodDep, FromComponent("custom")]:
            events.append("method")
            return MethodDep()

        @provide(scope=scope)
        @staticmethod
        def get_static() -> Annotated[StaticDep, FromComponent("custom")]:
            events.append("static")
            return StaticDep()

        @provide(scope=scope)
        @classmethod
        def get_classmethod(cls) -> Annotated[ClassMethodDep, FromComponent("custom")]:
            events.append("classmethod")
            return ClassMethodDep()

        @provide(scope=scope)
        def get_generator(
            self,
        ) -> Iterator[Annotated[GeneratorDep, FromComponent("custom")]]:
            events.append("generator_enter")
            yield GeneratorDep()
            events.append("generator_exit")

    class CustomCompProvider(Provider):
        component = "provider_comp"

        @provide(scope=scope)
        def get_default_comp(self) -> Annotated[DefaultCompDep, FromComponent()]:
            events.append("default_comp")
            return DefaultCompDep()

    container = make_container(AnnotatedProvider(), CustomCompProvider())
    assert events == []

    with container:
        if scope is AshkaScope.BOOTSTRAP:
            assert set(events) == {
                "method",
                "static",
                "classmethod",
                "generator_enter",
                "default_comp",
            }
        else:
            assert events == []

        assert isinstance(container.get(MethodDep, component="custom"), MethodDep)
        assert isinstance(container.get(StaticDep, component="custom"), StaticDep)
        assert isinstance(
            container.get(ClassMethodDep, component="custom"), ClassMethodDep
        )
        assert isinstance(container.get(GeneratorDep, component="custom"), GeneratorDep)
        assert isinstance(container.get(DefaultCompDep), DefaultCompDep)

        with pytest.raises(NoFactoryError):
            container.get(MethodDep)
        with pytest.raises(NoFactoryError):
            container.get(GeneratorDep)
        with pytest.raises(NoFactoryError):
            container.get(DefaultCompDep, component="provider_comp")

    assert "generator_exit" in events


@pytest.mark.asyncio
@pytest.mark.parametrize("scope", [Scope.APP, AshkaScope.BOOTSTRAP])
async def test_annotated_from_component_async(scope: BaseScope):
    events: list[str] = []

    class AsyncAnnotatedProvider(Provider):
        @provide(scope=scope)
        async def get_method(self) -> Annotated[MethodDep, FromComponent("custom")]:
            events.append("method")
            return MethodDep()

        @provide(scope=scope)
        async def get_generator(
            self,
        ) -> AsyncIterator[Annotated[GeneratorDep, FromComponent("custom")]]:
            events.append("generator_enter")
            yield GeneratorDep()
            events.append("generator_exit")

    container = make_async_container(AsyncAnnotatedProvider())
    assert events == []

    async with container:
        if scope is AshkaScope.BOOTSTRAP:
            assert set(events) == {"method", "generator_enter"}
        else:
            assert events == []

        assert isinstance(await container.get(MethodDep, component="custom"), MethodDep)
        assert isinstance(
            await container.get(GeneratorDep, component="custom"), GeneratorDep
        )

        with pytest.raises(NoFactoryError):
            await container.get(MethodDep)
        with pytest.raises(NoFactoryError):
            await container.get(GeneratorDep)

    assert "generator_exit" in events
