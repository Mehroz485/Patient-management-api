import json
from typing import Annotated, Literal, Optional
from fastapi import FastAPI, HTTPException, Path, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field

app = FastAPI()


class PatientUpdate(BaseModel):
    name: Annotated[
        Optional[str],
        Field(default=None, description="Name of the patient", examples=["ashir"]),
    ]
    city: Annotated[
        Optional[str],
        Field(default=None, description="City of the patient", examples=["Islamabad"]),
    ]
    age: Annotated[
        Optional[int],
        Field(default=None, description="Age of the patient", examples=[20]),
    ]
    gender: Annotated[
        Optional[Literal["male", "female", "others"]],
        Field(default=None, description="Gender of the patient", examples=["male"]),
    ]
    height: Annotated[
        Optional[float],
        Field(
            default=None,
            gt=0,
            description="Height of the patient in meters",
            examples=[1.82],
        ),
    ]
    weight: Annotated[
        Optional[float],
        Field(
            default=None,
            gt=0,
            description="Weight of the patient in kgs",
            examples=[70.0],
        ),
    ]


class Patient(BaseModel):
    id: Annotated[str, Field(..., description="ID of patient", examples=["P001"])]
    name: Annotated[
        str, Field(..., description="Name of the patient", examples=["ashir"])
    ]
    city: Annotated[
        str, Field(..., description="City of the patient", examples=["Islamabad"])
    ]
    age: Annotated[
        int, Field(..., description="Age of the patient", examples=[20])
    ]
    gender: Annotated[
        Literal["male", "female", "others"],
        Field(..., description="Gender of the patient", examples=["male"]),
    ]
    height: Annotated[
        float,
        Field(
            ...,
            gt=0,
            description="Height of the patient in meters",
            examples=[1.82],
        ),
    ]
    weight: Annotated[
        float,
        Field(
            ...,
            gt=0,
            description="Weight of the patient in kgs",
            examples=[70.0],
        ),
    ]

    @computed_field
    @property
    def bmi(self) -> float:
        return round(self.weight / (self.height ** 2), 2)

    @computed_field
    @property
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return "Underweight"
        elif self.bmi < 25:
            return "Normal"
        elif self.bmi < 30:
            return "Overweight"
        else:
            return "Obese"


def load_data():
    try:
        with open("patients.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_data(data):
    with open("patients.json", "w") as f:
        json.dump(data, f, indent=4)


@app.get("/")
def hello():
    return {"message": "Patient management system API"}


@app.get("/about")
def get_about():
    return {
        "message": "Hello, this is a fully functional API to manage patients"
    }


@app.get("/view")
def view():
    data = load_data()
    return data


@app.get("/sort")
def sort_patients(
    sort_by: str = Query(
        ..., description="Sort on the basis of height, weight, bmi"
    ),
    order: str = Query("asc", description="Sort in asc or desc order"),
):
    valid_fields = ["height", "weight", "bmi"]
    if sort_by not in valid_fields:
        raise HTTPException(
            status_code=400, detail=f"Invalid field, choose from {valid_fields}"
        )

    if order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400, detail="Invalid order, choose between asc and desc"
        )

    data = load_data()
    sort_order = True if order == "desc" else False
    sorted_data = sorted(
        data.values(), key=lambda x: x.get(sort_by, 0), reverse=sort_order
    )
    return sorted_data


@app.get("/patient/{patient_id}")
def view_patient(
    patient_id: str = Path(
        ..., description="id of the patient", examples=["P001"]
    )
):
    data = load_data()
    if patient_id in data:
        return data[patient_id]
    raise HTTPException(status_code=404, detail="Patient not found")


@app.post("/create")
def create_patient(patient: Patient):
    data = load_data()
    if patient.id in data:
        raise HTTPException(status_code=400, detail="Patient already exists")

    data[patient.id] = patient.model_dump()
    save_data(data)
    return JSONResponse(
        status_code=201, content={"message": "Patient added successfully"}
    )


@app.put("/edit/{patient_id}")
def update_patient(patient_id: str, patient_update: PatientUpdate):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient not found")

    existing_patient_info = data[patient_id]
    updated_fields = patient_update.model_dump(exclude_unset=True)

    for key, value in updated_fields.items():
        existing_patient_info[key] = value

    existing_patient_info.pop("bmi", None)
    existing_patient_info.pop("verdict", None)

    existing_patient_info["id"] = patient_id
    patient_pydantic_object = Patient(**existing_patient_info)

    data[patient_id] = patient_pydantic_object.model_dump()

    save_data(data)

    return JSONResponse(
        status_code=200, content={"message": "Successfully updated"}
    )


@app.delete("/delete/{patient_id}")
def delete_patient(
    patient_id: str = Path(..., description="id of the patient", examples=["P001"])
):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient not found")

    del data[patient_id]
    save_data(data)

    return JSONResponse(
        status_code=200, content={"message": "Successfully deleted"}
    )