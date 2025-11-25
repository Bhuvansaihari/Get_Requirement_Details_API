"""
Pydantic models for API requests and responses
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Union
from decimal import Decimal


class RequirementDetailsResponse(BaseModel):
    """Response model for requirement details"""
    model_config = ConfigDict(
        populate_by_name=True,
        json_schema_extra={
            "example": {
                "JobTitle": "Software Engineer",
                "City": "New York",
                "ZIPCode": "10001",
                "Duration": "12 months",
                "ShiftTimingFrom": "09:00",
                "ShiftTimingTo": "18:00",
                "HoursPerWeek": 37.5,
                "MinPayRate": 50000.0,
                "MaxPayRate": 80000.0,
                "JobDescription": "Job description here..."
            }
        }
    )
    
    JobTitle: Optional[str] = Field(None, alias="JobTitleText")
    City: Optional[str] = Field(None, alias="CityName")
    ZIPCode: Optional[Union[str, int]] = None
    Duration: Optional[str] = Field(None, alias="RequirementDuration")
    ShiftTimingFrom: Optional[str] = Field(None, alias="RequirementShiftTimingFrom")
    ShiftTimingTo: Optional[str] = Field(None, alias="RequirementShiftTimingTo")
    HoursPerWeek: Optional[Union[Decimal, float, str]] = Field(None, alias="RequirementHoursPerWeek")
    MinPayRate: Optional[Union[Decimal, float]] = None
    MaxPayRate: Optional[Union[Decimal, float]] = None
    JobDescription: Optional[str] = Field(None, alias="RequirementJobDescription")

