import json
from pathlib import Path
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
import enum
import re

SCENE_ID_PATTERN = r"^SC[0-9]{3}$"


class EasingFn(str, enum.Enum):
    linear = "linear"
    in_ = "in"
    out = "out"
    in_out = "in_out"
    out_back = "out_back"
    out_elastic = "out_elastic"
    out_bounce = "out_bounce"


class CameraMovement(str, enum.Enum):
    slow_zoom_in = "slow_zoom_in"
    slow_zoom_out = "slow_zoom_out"
    slow_pan = "slow_pan"
    pan_left = "pan_left"
    pan_right = "pan_right"
    static = "static"


class ActionType(str, enum.Enum):
    stand = "stand"
    walking = "walking"
    running = "running"
    sitting = "sitting"
    point = "point"
    wave = "wave"
    look_left = "look_left"
    look_right = "look_right"
    look_at_board = "look_at_board"
    explain = "explain"
    react_surprise = "react_surprise"
    talking = "talking"
    shocked = "shocked"


class ExType(str, enum.Enum):
    neutral = "neutral"
    happy = "happy"
    sad = "sad"
    surprised = "surprised"
    confused = "confused"
    confident = "confident"
    thinking = "thinking"
    talking = "talking"


class SceneConfig(BaseModel):
    scene_id: str = Field(
        ..., description="Unique permanent identifier: SC001..SC150"
    )
    duration: float = Field(
        ..., ge=1.0, le=10.0, description="Target seconds (3-5 preferred)"
    )
    audio_start: float = Field(
        ..., ge=0.0, description="Start time in narration audio (seconds)"
    )
    audio_end: float = Field(
        ..., ge=0.0, description="End time in narration audio (seconds)"
    )
    narration: str = Field(
        ..., description="Exact text heard in this segment"
    )
    visual_description: str = Field(
        ..., description="What audience should see"
    )
    character: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Override action/expression/pose; merged with defaults",
    )
    environment: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Background, props, camera movement, lighting",
    )
    camera: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Camera movement + zoom/pan params",
    )
    animation: Dict[str, Any] = Field(
        default_factory=lambda: {"style": "2d_geometric", "fps": 30}
    )
    audio_fade_in: float = Field(
        default=0.1, ge=0.0, le=1.0, description="Audio fade-in seconds"
    )
    audio_fade_out: float = Field(
        default=0.1, ge=0.0, le=1.0, description="Audio fade-out seconds"
    )
    subtitles: bool = Field(
        default=False, description="Generate on-screen subtitles for this segment"
    )

    @validator("scene_id")
    def valid_scene_id(cls, v):
        if not re.match(r"^SC[0-9]{3}$", v):
            raise ValueError("scene_id must match SC###")
        return v

    @validator("audio_end")
    def end_after_start(cls, v, values):
        if values and v is not None and values["audio_start"] is not None and v <= values["audio_start"]:
            raise ValueError("audio_end must be greater than audio_start")
        return v

    def to_dict(self):
        return {k: v for k, v in self.model_dump().items() if v is not None}


class SceneManifest(BaseModel):
    scenes: List[SceneConfig] = Field(default_factory=list)
    total_narration_seconds: float = Field(default=0.0)
    total_video_seconds: float = Field(default=0.0)
    last_updated: str = Field(
        default_factory=lambda: __import__("datetime").datetime.utcnow().isoformat() + "Z"
    )
    version: int = Field(default=1)

    def add(self, sc: SceneConfig):
        exists = [s for s in self.scenes if s.scene_id == sc.scene_id]
        if exists:
            raise ValueError(f"Duplicate scene_id {sc.scene_id}")
        self.scenes.append(sc)
        self.total_narration_seconds += sc.duration

    def ordered_ids(self):
        nums = [int(s.scene_id[2:]) for s in self.scenes]
        for i in range(len(nums) - 1):
            if nums[i] > nums[i + 1]:
                self.scenes[i], self.scenes[i + 1] = self.scenes[i + 1], self.scenes[i]
        return [s.scene_id for s in self.scenes]

    def to_json_path(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(self.model_dump(), f, indent=2)

    @staticmethod
    def from_json(path: str):
        import json
        with open(path) as f:
            data = json.load(f)
        from pydantic import TypeAdapter
        adapter = TypeAdapter(SceneManifest)
        return adapter.validate_python(data)