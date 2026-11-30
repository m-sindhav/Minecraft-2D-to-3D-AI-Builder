from typing import List, Optional
from pydantic import BaseModel, Field


class Block(BaseModel):
    block_type: str = Field(description="Type of the block")
    x: int = Field(description="X coordinate of the block")
    y: int = Field(description="Y coordinate of the block")
    z: int = Field(description="Z coordinate of the block")
    facing: Optional[str] = Field(
        default=None,
        description="Facing direction of the block"
    )


class FillOperation(BaseModel):
    block_type: str = Field(description="Type of the block")
    x1: int = Field(description="Start X coordinate")
    y1: int = Field(description="Start Y coordinate")
    z1: int = Field(description="Start Z coordinate")
    x2: int = Field(description="End X coordinate")
    y2: int = Field(description="End Y coordinate")
    z2: int = Field(description="End Z coordinate")


class MinecraftBuild(BaseModel):
    schematic_name: str = Field(description="Name of the schematic")
    blocks: List[Block] = Field(default_factory=list, description="Single blocks")
    fills: List[FillOperation] = Field(default_factory=list, description="Compressed fill operations")