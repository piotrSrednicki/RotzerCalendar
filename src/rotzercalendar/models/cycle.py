"""Validated, versioned cycle and daily-observation data models."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import TypeVar

_MAX_TEMPERATURE_DECIMAL_PLACES = 2


class Bleeding(StrEnum):
    """Observed bleeding category.

    Attributes:
        NONE: No bleeding recorded.
        SPOTTING: Spotting recorded.
        LIGHT: Light bleeding recorded.
        MODERATE: Moderate bleeding recorded.
        HEAVY: Heavy bleeding recorded.
    """

    NONE = "none"
    SPOTTING = "spotting"
    LIGHT = "light"
    MODERATE = "moderate"
    HEAVY = "heavy"


class TemperatureSite(StrEnum):
    """Body site used for a basal-temperature measurement.

    Attributes:
        MOUTH: Oral temperature measurement site.
        VAGINA: Vaginal temperature measurement site.
        RECTUM: Rectal temperature measurement site.
    """

    MOUTH = "mouth"
    VAGINA = "vagina"
    RECTUM = "rectum"


class TemperatureDisturbance(StrEnum):
    """Reason a temperature reading may be disturbed.

    Attributes:
        ILLNESS_OR_FEVER: Illness or fever affecting the reading.
        ALCOHOL: Alcohol affecting the reading.
        LATE_BEDTIME: Late bedtime affecting the reading.
        SHORT_OR_INTERRUPTED_SLEEP: Short or interrupted sleep affecting the
            reading.
        THERMOMETER_CHANGE: Thermometer change affecting the reading.
        OTHER: Another factor affecting the reading.
    """

    ILLNESS_OR_FEVER = "illness_or_fever"
    ALCOHOL = "alcohol"
    LATE_BEDTIME = "late_bedtime"
    SHORT_OR_INTERRUPTED_SLEEP = "short_or_interrupted_sleep"
    THERMOMETER_CHANGE = "thermometer_change"
    OTHER = "other"


class MucusSensation(StrEnum):
    """Observed cervical-mucus sensation.

    Attributes:
        DRY: Dry mucus sensation.
        MOIST: Moist mucus sensation.
        SLIPPERY_OR_WET: Slippery or wet mucus sensation.
        CAREFUL_OBSERVATION: Careful mucus observation.
    """

    DRY = "dry"
    MOIST = "moist"
    SLIPPERY_OR_WET = "slippery_or_wet"
    CAREFUL_OBSERVATION = "careful_observation"


class MucusQuality(StrEnum):
    """Observed cervical-mucus appearance or quality.

    Attributes:
        CLOUDY: Cloudy mucus quality.
        WHITISH: Whitish mucus quality.
        YELLOWISH: Yellowish mucus quality.
        CREAMY: Creamy mucus quality.
        STICKY_OR_THICK: Sticky or thick mucus quality.
        CLEAR_OR_GLASSY: Clear or glassy mucus quality.
        STRETCHY: Stretchy mucus quality.
        EGG_WHITE_LIKE: Egg-white-like mucus quality.
    """

    CLOUDY = "cloudy"
    WHITISH = "whitish"
    YELLOWISH = "yellowish"
    CREAMY = "creamy"
    STICKY_OR_THICK = "sticky_or_thick"
    CLEAR_OR_GLASSY = "clear_or_glassy"
    STRETCHY = "stretchy"
    EGG_WHITE_LIKE = "egg_white_like"


class CervixPosition(StrEnum):
    """Observed cervix position.

    Attributes:
        LOW: Low cervix position.
        MEDIUM: Medium cervix position or consistency.
        HIGH: High cervix position.
    """

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class CervixConsistency(StrEnum):
    """Observed cervix consistency.

    Attributes:
        FIRM: Firm cervix consistency.
        MEDIUM: Medium cervix position or consistency.
        SOFT: Soft cervix consistency.
    """

    FIRM = "firm"
    MEDIUM = "medium"
    SOFT = "soft"


class CervixOpening(StrEnum):
    """Observed cervix opening.

    Attributes:
        CLOSED: Closed cervix opening.
        SLIGHTLY_OPEN: Slightly open cervix opening.
        OPEN: Open cervix opening.
    """

    CLOSED = "closed"
    SLIGHTLY_OPEN = "slightly_open"
    OPEN = "open"


EnumType = TypeVar("EnumType", bound=StrEnum)


def _validate_observation_field_types(observation: DailyObservation) -> None:
    """Perform the validate observation field types operation.

    Args:
        observation (DailyObservation): Daily observation being processed.

    Returns:
        None: No value is returned.

    Raises:
        TypeError: If a field has an invalid type.
    """
    if isinstance(observation.observed_on, datetime) or not isinstance(
        observation.observed_on, date
    ):
        raise TypeError("observed_on must be a date")
    if observation.measured_at is not None and not isinstance(
        observation.measured_at, time
    ):
        raise TypeError("measured_at must be a time or None")
    if observation.temperature_site is not None and not isinstance(
        observation.temperature_site, TemperatureSite
    ):
        raise TypeError("temperature_site must be a TemperatureSite or None")
    if not isinstance(observation.temperature_disturbances, frozenset) or not all(
        isinstance(disturbance, TemperatureDisturbance)
        for disturbance in observation.temperature_disturbances
    ):
        raise TypeError(
            "temperature_disturbances must be a frozenset of "
            "TemperatureDisturbance values"
        )
    if not isinstance(observation.bleeding, Bleeding):
        raise TypeError("bleeding must be a Bleeding")
    if observation.mucus_sensation is not None and not isinstance(
        observation.mucus_sensation, MucusSensation
    ):
        raise TypeError("mucus_sensation must be a MucusSensation or None")
    if not isinstance(observation.mucus_qualities, frozenset) or not all(
        isinstance(quality, MucusQuality) for quality in observation.mucus_qualities
    ):
        raise TypeError("mucus_qualities must be a frozenset of MucusQuality values")
    if not isinstance(observation.mucus_peak, bool):
        raise TypeError("mucus_peak must be a boolean")
    _validate_cervix_field_types(observation)
    _validate_optional_boolean_types(observation)


def _validate_cervix_field_types(observation: DailyObservation) -> None:
    """Perform the validate cervix field types operation.

    Args:
        observation (DailyObservation): Daily observation being processed.

    Returns:
        None: No value is returned.

    Raises:
        TypeError: If a field has an invalid type.
    """
    if observation.cervix_position is not None and not isinstance(
        observation.cervix_position, CervixPosition
    ):
        raise TypeError("cervix_position must be a CervixPosition or None")
    if observation.cervix_consistency is not None and not isinstance(
        observation.cervix_consistency, CervixConsistency
    ):
        raise TypeError("cervix_consistency must be a CervixConsistency or None")
    if observation.cervix_opening is not None and not isinstance(
        observation.cervix_opening, CervixOpening
    ):
        raise TypeError("cervix_opening must be a CervixOpening or None")


def _validate_optional_boolean_types(observation: DailyObservation) -> None:
    """Perform the validate optional boolean types operation.

    Args:
        observation (DailyObservation): Daily observation being processed.

    Returns:
        None: No value is returned.

    Raises:
        TypeError: If a field has an invalid type.
    """
    for field_name, value in (
        ("ovulation_pain", observation.ovulation_pain),
        ("breast_symptom", observation.breast_symptom),
        ("intercourse", observation.intercourse),
        ("lh_test_positive", observation.lh_test_positive),
    ):
        if value is not None and not isinstance(value, bool):
            raise TypeError(f"{field_name} must be a boolean or None")


@dataclass(frozen=True, slots=True)
class DailyObservation:
    """Observations recorded for one calendar day.

    Attributes:
        observed_on (date): Calendar date on which the observation was recorded.
        temperature_c (Decimal | None): Measured basal temperature in degrees
            Celsius.
        measured_at (time | None): Local time at which the temperature was measured.
        temperature_site (TemperatureSite | None): Body site used for the
            temperature measurement.
        temperature_disturbances (frozenset[TemperatureDisturbance]): Factors that
            may affect the temperature reading.
        bleeding (Bleeding): Bleeding category recorded for the day.
        mucus_sensation (MucusSensation | None): Cervical-mucus sensation recorded
            for the day.
        mucus_qualities (frozenset[MucusQuality]): Cervical-mucus qualities recorded
            for the day.
        mucus_peak (bool): Whether the day was marked as the mucus peak.
        cervix_position (CervixPosition | None): Cervix position recorded for the
            day.
        cervix_consistency (CervixConsistency | None): Cervix consistency recorded
            for the day.
        cervix_opening (CervixOpening | None): Cervix opening recorded for the day.
        ovulation_pain (bool | None): Whether ovulation pain was recorded.
        breast_symptom (bool | None): Whether breast symptoms were recorded.
        intercourse (bool | None): Whether intercourse was recorded.
        lh_test_positive (bool | None): Whether an LH test was positive.
        notes (str): Free-text notes recorded for the cycle or observation.
    """

    observed_on: date
    temperature_c: Decimal | None = None
    measured_at: time | None = None
    temperature_site: TemperatureSite | None = None
    temperature_disturbances: frozenset[TemperatureDisturbance] = field(
        default_factory=frozenset
    )
    bleeding: Bleeding = Bleeding.NONE
    mucus_sensation: MucusSensation | None = None
    mucus_qualities: frozenset[MucusQuality] = field(default_factory=frozenset)
    mucus_peak: bool = False
    cervix_position: CervixPosition | None = None
    cervix_consistency: CervixConsistency | None = None
    cervix_opening: CervixOpening | None = None
    ovulation_pain: bool | None = None
    breast_symptom: bool | None = None
    intercourse: bool | None = None
    lh_test_positive: bool | None = None
    notes: str = ""

    def __post_init__(self) -> None:
        """Initialize validated instance state.

        Returns:
            None: No value is returned.

        Raises:
            TypeError: If a field has an invalid type.
            ValueError: If a field value is invalid.
        """
        _validate_observation_field_types(self)
        if self.temperature_c is not None:
            if not isinstance(self.temperature_c, Decimal):
                raise TypeError("temperature_c must be a Decimal")
            if not self.temperature_c.is_finite():
                raise ValueError("temperature_c must be finite")
            if not Decimal("35.50") <= self.temperature_c <= Decimal("40.00"):
                raise ValueError("temperature_c must be between 35.50 and 40.00")
            exponent = self.temperature_c.as_tuple().exponent
            if not isinstance(exponent, int) or exponent < (
                -_MAX_TEMPERATURE_DECIMAL_PLACES
            ):
                raise ValueError("temperature_c must have at most two decimal places")
            if self.measured_at is None or self.temperature_site is None:
                raise ValueError(
                    "measured_at and temperature_site are required with temperature_c"
                )
        elif self.measured_at is not None or self.temperature_site is not None:
            raise ValueError("temperature measurement details require temperature_c")
        elif self.temperature_disturbances:
            raise ValueError(
                "temperature disturbances require a temperature measurement"
            )
        if not isinstance(self.notes, str):
            raise TypeError("notes must be a string")


@dataclass(frozen=True, slots=True)
class Cycle:
    """A cycle and its date-indexed daily observations.

    Attributes:
        cycle_id (str): Identifier used to distinguish the cycle.
        start_date (date): Calendar date on which the cycle began.
        end_date (date | None): Optional calendar date on which the cycle ended.
        notes (str): Free-text notes recorded for the cycle or observation.
        observations (tuple[DailyObservation, ...]): Daily observations recorded for
            the cycle.
    """

    cycle_id: str
    start_date: date
    end_date: date | None = None
    notes: str = ""
    observations: tuple[DailyObservation, ...] = ()

    def __post_init__(self) -> None:
        """Initialize validated instance state.

        Returns:
            None: No value is returned.

        Raises:
            TypeError: If a field has an invalid type.
            ValueError: If a field value is invalid.
        """
        if not isinstance(self.cycle_id, str):
            raise TypeError("cycle_id must be a string")
        if not self.cycle_id.strip():
            raise ValueError("cycle_id must not be empty")
        if isinstance(self.start_date, datetime) or not isinstance(
            self.start_date, date
        ):
            raise TypeError("start_date must be a date")
        if self.end_date is not None and (
            isinstance(self.end_date, datetime) or not isinstance(self.end_date, date)
        ):
            raise TypeError("end_date must be a date or None")
        if self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("end_date cannot be before start_date")
        if not isinstance(self.notes, str):
            raise TypeError("notes must be a string")
        if not isinstance(self.observations, tuple) or not all(
            isinstance(observation, DailyObservation)
            for observation in self.observations
        ):
            raise TypeError("observations must be a tuple of DailyObservation values")

        observed_dates = [observation.observed_on for observation in self.observations]
        if len(observed_dates) != len(set(observed_dates)):
            raise ValueError("a cycle cannot contain multiple observations per date")
        for observed_on in observed_dates:
            if observed_on < self.start_date:
                raise ValueError("observations cannot be before the cycle start")
            if self.end_date is not None and observed_on > self.end_date:
                raise ValueError("observations cannot be after the cycle end")

    def to_json(self) -> str:
        """Serialize this cycle as versioned JSON.

        Returns:
            str: Text value produced by the operation.
        """
        return json.dumps(
            {
                "schema_version": 1,
                "cycle_id": self.cycle_id,
                "start_date": self.start_date.isoformat(),
                "end_date": self.end_date.isoformat() if self.end_date else None,
                "notes": self.notes,
                "observations": [
                    _observation_to_dict(observation)
                    for observation in self.observations
                ],
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )

    @classmethod
    def from_json(cls, serialized: str) -> Cycle:
        """Deserialize a supported version of a cycle JSON document.

        Args:
            serialized (str): Value used by from json.

        Returns:
            Cycle: Value produced by from json.

        Raises:
            ValueError: If a field value is invalid.
        """
        try:
            data = json.loads(serialized)
        except (json.JSONDecodeError, TypeError) as error:
            raise ValueError("cycle data must be valid JSON") from error
        if not isinstance(data, dict):
            raise ValueError("cycle JSON must contain an object")
        if data.get("schema_version") != 1:
            raise ValueError("unsupported cycle schema version")
        observations = data.get("observations")
        if not isinstance(observations, list):
            raise ValueError("observations must be a list")
        end_date_value = data.get("end_date")
        return cls(
            cycle_id=_required_string(data, "cycle_id"),
            start_date=_parse_date(data.get("start_date"), "start_date"),
            end_date=(
                _parse_date(end_date_value, "end_date")
                if end_date_value is not None
                else None
            ),
            notes=_string_value(data.get("notes", ""), "notes"),
            observations=tuple(_observation_from_dict(item) for item in observations),
        )


def _observation_to_dict(observation: DailyObservation) -> dict[str, object]:
    """Perform the observation to dict operation.

    Args:
        observation (DailyObservation): Daily observation being processed.

    Returns:
        dict[str, object]: Mapping produced by the operation.
    """
    return {
        "observed_on": observation.observed_on.isoformat(),
        "temperature_c": (
            str(observation.temperature_c)
            if observation.temperature_c is not None
            else None
        ),
        "measured_at": (
            observation.measured_at.isoformat()
            if observation.measured_at is not None
            else None
        ),
        "temperature_site": _enum_string(observation.temperature_site),
        "temperature_disturbances": sorted(
            disturbance.value for disturbance in observation.temperature_disturbances
        ),
        "bleeding": observation.bleeding.value,
        "mucus_sensation": _enum_string(observation.mucus_sensation),
        "mucus_qualities": sorted(
            quality.value for quality in observation.mucus_qualities
        ),
        "mucus_peak": observation.mucus_peak,
        "cervix_position": _enum_string(observation.cervix_position),
        "cervix_consistency": _enum_string(observation.cervix_consistency),
        "cervix_opening": _enum_string(observation.cervix_opening),
        "ovulation_pain": observation.ovulation_pain,
        "breast_symptom": observation.breast_symptom,
        "intercourse": observation.intercourse,
        "lh_test_positive": observation.lh_test_positive,
        "notes": observation.notes,
    }


def _observation_from_dict(data: object) -> DailyObservation:
    """Perform the observation from dict operation.

    Args:
        data (object): Mapping containing the serialized values.

    Returns:
        DailyObservation: Value produced by observation from dict.

    Raises:
        ValueError: If a field value is invalid.
    """
    if not isinstance(data, dict):
        raise ValueError("each observation must be an object")
    temperature = data.get("temperature_c")
    try:
        temperature_c = Decimal(temperature) if isinstance(temperature, str) else None
    except InvalidOperation as error:
        raise ValueError("temperature_c must be a decimal string") from error
    if temperature is not None and temperature_c is None:
        raise ValueError("temperature_c must be a decimal string or null")

    measured_at_value = data.get("measured_at")
    try:
        measured_at = (
            time.fromisoformat(measured_at_value)
            if isinstance(measured_at_value, str)
            else None
        )
    except ValueError as error:
        raise ValueError("measured_at must be an ISO time") from error
    if measured_at_value is not None and measured_at is None:
        raise ValueError("measured_at must be an ISO time or null")

    return DailyObservation(
        observed_on=_parse_date(data.get("observed_on"), "observed_on"),
        temperature_c=temperature_c,
        measured_at=measured_at,
        temperature_site=_optional_enum(
            TemperatureSite, data.get("temperature_site"), "temperature_site"
        ),
        temperature_disturbances=_enum_set(
            TemperatureDisturbance,
            data.get("temperature_disturbances", []),
            "temperature_disturbances",
        ),
        bleeding=_enum_value(
            Bleeding, data.get("bleeding", Bleeding.NONE.value), "bleeding"
        ),
        mucus_sensation=_optional_enum(
            MucusSensation, data.get("mucus_sensation"), "mucus_sensation"
        ),
        mucus_qualities=_enum_set(
            MucusQuality,
            data.get("mucus_qualities", []),
            "mucus_qualities",
        ),
        mucus_peak=_bool_value(data.get("mucus_peak", False), "mucus_peak"),
        cervix_position=_optional_enum(
            CervixPosition, data.get("cervix_position"), "cervix_position"
        ),
        cervix_consistency=_optional_enum(
            CervixConsistency,
            data.get("cervix_consistency"),
            "cervix_consistency",
        ),
        cervix_opening=_optional_enum(
            CervixOpening, data.get("cervix_opening"), "cervix_opening"
        ),
        ovulation_pain=_optional_bool(data.get("ovulation_pain"), "ovulation_pain"),
        breast_symptom=_optional_bool(data.get("breast_symptom"), "breast_symptom"),
        intercourse=_optional_bool(data.get("intercourse"), "intercourse"),
        lh_test_positive=_optional_bool(
            data.get("lh_test_positive"), "lh_test_positive"
        ),
        notes=_string_value(data.get("notes", ""), "notes"),
    )


def _enum_string(value: StrEnum | None) -> str | None:
    """Perform the enum string operation.

    Args:
        value (StrEnum | None): Value supplied for validation.

    Returns:
        str | None: str value, or None when unavailable.
    """
    return value.value if value is not None else None


def _enum_value(enum_type: type[EnumType], value: object, field_name: str) -> EnumType:
    """Perform the enum value operation.

    Args:
        enum_type (type[EnumType]): Enumeration type used to validate the value.
        value (object): Value supplied for validation.
        field_name (str): Name of the field being validated.

    Returns:
        EnumType: Value produced by enum value.

    Raises:
        ValueError: If a field value is invalid.
    """
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    try:
        return enum_type(value)
    except ValueError as error:
        raise ValueError(f"invalid {field_name}: {value}") from error


def _optional_enum(
    enum_type: type[EnumType], value: object, field_name: str
) -> EnumType | None:
    """Perform the optional enum operation.

    Args:
        enum_type (type[EnumType]): Enumeration type used to validate the value.
        value (object): Value supplied for validation.
        field_name (str): Name of the field being validated.

    Returns:
        EnumType | None: EnumType value, or None when unavailable.
    """
    return None if value is None else _enum_value(enum_type, value, field_name)


def _enum_set(
    enum_type: type[EnumType], value: object, field_name: str
) -> frozenset[EnumType]:
    """Perform the enum set operation.

    Args:
        enum_type (type[EnumType]): Enumeration type used to validate the value.
        value (object): Value supplied for validation.
        field_name (str): Name of the field being validated.

    Returns:
        frozenset[EnumType]: Value produced by enum set.

    Raises:
        ValueError: If a field value is invalid.
    """
    if not isinstance(value, list):
        raise ValueError(f"{field_name} must be a list")
    return frozenset(_enum_value(enum_type, item, field_name) for item in value)


def _parse_date(value: object, field_name: str) -> date:
    """Perform the parse date operation.

    Args:
        value (object): Value supplied for validation.
        field_name (str): Name of the field being validated.

    Returns:
        date: Value produced by parse date.

    Raises:
        ValueError: If a field value is invalid.
    """
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be an ISO date")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{field_name} must be an ISO date") from error


def _required_string(data: dict[str, object], key: str) -> str:
    """Perform the required string operation.

    Args:
        data (dict[str, object]): Mapping containing the serialized values.
        key (str): Key whose value is being read.

    Returns:
        str: Text value produced by the operation.
    """
    return _string_value(data.get(key), key)


def _string_value(value: object, field_name: str) -> str:
    """Perform the string value operation.

    Args:
        value (object): Value supplied for validation.
        field_name (str): Name of the field being validated.

    Returns:
        str: Text value produced by the operation.

    Raises:
        ValueError: If a field value is invalid.
    """
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    return value


def _bool_value(value: object, field_name: str) -> bool:
    """Perform the bool value operation.

    Args:
        value (object): Value supplied for validation.
        field_name (str): Name of the field being validated.

    Returns:
        bool: Whether the requested condition is satisfied.

    Raises:
        ValueError: If a field value is invalid.
    """
    if not isinstance(value, bool):
        raise ValueError(f"{field_name} must be a boolean")
    return value


def _optional_bool(value: object, field_name: str) -> bool | None:
    """Perform the optional bool operation.

    Args:
        value (object): Value supplied for validation.
        field_name (str): Name of the field being validated.

    Returns:
        bool | None: bool value, or None when unavailable.
    """
    return None if value is None else _bool_value(value, field_name)
