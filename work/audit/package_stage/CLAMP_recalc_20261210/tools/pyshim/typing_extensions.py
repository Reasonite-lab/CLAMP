# minimal shim for python-docx on this runtime
import typing
TypeAlias = getattr(typing, "TypeAlias", str)
TypedDict = getattr(typing, "TypedDict", dict)
Protocol = typing.Protocol
runtime_checkable = typing.runtime_checkable
Literal = typing.Literal
Final = typing.Final
Self = typing.TypeVar("Self")
