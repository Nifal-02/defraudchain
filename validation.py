# This file's job: check that a submitted claim's fields are all
# values the AI model actually knows how to handle, BEFORE we hand
# the data to ai_service.predict_claim(). This is what would have
# caught the "unseen labels: ''" bug immediately, with a clear error
# message, instead of a crash deep inside the model code.
#
# These lists are deliberately kept in sync with the frontend's
# OPTIONS / DISCRETE_NUMERIC_OPTIONS objects — if you ever add a new
# dropdown choice on the frontend, add it here too, or valid claims
# will start getting rejected.

CATEGORICAL_FIELDS = {
    "Month": {"Apr", "Aug", "Dec", "Feb", "Jan", "Jul", "Jun", "Mar", "May", "Nov", "Oct", "Sep"},
    "DayOfWeek": {"Friday", "Monday", "Saturday", "Sunday", "Thursday", "Tuesday", "Wednesday"},
    # NOTE: this includes discontinued brands (Mercury, Pontiac, Saab, Saturn)
    # even though the frontend hides them from the dropdown — the trained
    # model still needs to recognise them if they're ever sent internally.
    "Make": {"Accura", "BMW", "Chevrolet", "Dodge", "Ferrari", "Ford", "Honda", "Jaguar",
              "Lexus", "Mazda", "Mecedes", "Mercury", "Nisson", "Pontiac", "Porche",
              "Saab", "Saturn", "Toyota", "VW"},
    "AccidentArea": {"Rural", "Urban"},
    "DayOfWeekClaimed": {"Friday", "Monday", "Saturday", "Sunday", "Thursday", "Tuesday", "Wednesday"},
    "MonthClaimed": {"Apr", "Aug", "Dec", "Feb", "Jan", "Jul", "Jun", "Mar", "May", "Nov", "Oct", "Sep"},
    "Sex": {"Female", "Male"},
    "MaritalStatus": {"Divorced", "Married", "Single", "Widow"},
    "Fault": {"Policy Holder", "Third Party"},
    "PolicyType": {"Sedan - All Perils", "Sedan - Collision", "Sedan - Liability", "Sport - All Perils",
                    "Sport - Collision", "Sport - Liability", "Utility - All Perils", "Utility - Collision",
                    "Utility - Liability"},
    "VehicleCategory": {"Sedan", "Sport", "Utility"},
    "VehiclePrice": {"20000 to 29000", "30000 to 39000", "40000 to 59000", "60000 to 69000",
                      "less than 20000", "more than 69000"},
    "Days_Policy_Accident": {"1 to 7", "15 to 30", "8 to 15", "more than 30", "none"},
    "Days_Policy_Claim": {"15 to 30", "8 to 15", "more than 30", "none"},
    "PastNumberOfClaims": {"1", "2 to 4", "more than 4", "none"},
    "AgeOfVehicle": {"2 years", "3 years", "4 years", "5 years", "6 years", "7 years", "more than 7", "new"},
    "AgeOfPolicyHolder": {"16 to 17", "18 to 20", "21 to 25", "26 to 30", "31 to 35",
                           "36 to 40", "41 to 50", "51 to 65", "over 65"},
    "PoliceReportFiled": {"No", "Yes"},
    "WitnessPresent": {"No", "Yes"},
    "AgentType": {"External", "Internal"},
    "NumberOfSuppliments": {"1 to 2", "3 to 5", "more than 5", "none"},
    "AddressChange_Claim": {"1 year", "2 to 3 years", "4 to 8 years", "no change", "under 6 months"},
    "NumberOfCars": {"1 vehicle", "2 vehicles", "3 to 4", "5 to 8", "more than 8"},
    "BasePolicy": {"All Perils", "Collision", "Liability"},
}

# These arrive as strings (HTML <select> values are always strings) and
# must match one of a fixed, known set of options.
DISCRETE_NUMERIC_FIELDS = {
    "WeekOfMonth": {"1", "2", "3", "4", "5"},
    "WeekOfMonthClaimed": {"1", "2", "3", "4", "5"},
    "RepNumber": {str(n) for n in range(1, 17)},
    "Deductible": {"300", "400", "500", "700"},
    "DriverRating": {"1", "2", "3", "4"},
    "Year": {"1994", "1995", "1996"},
}

# This one is free-typed by the policyholder (their age), so instead of
# a fixed list we just sanity-check it's a real number in a sane range.
FREE_NUMERIC_FIELDS = {
    "Age": (16, 100),
}


def validate_claim_payload(data):
    """
    Checks a claim submission against the allowed values above.
    Returns a list of human-readable error strings — empty list means
    the data is valid and safe to hand to the AI model.
    """
    errors = []

    if not isinstance(data, dict):
        return ["Request body must be a JSON object"]

    for field, allowed_values in CATEGORICAL_FIELDS.items():
        value = data.get(field)
        if value not in allowed_values:
            errors.append(f"{field}: missing or not a recognised value")

    for field, allowed_values in DISCRETE_NUMERIC_FIELDS.items():
        value = data.get(field)
        if str(value) not in allowed_values:
            errors.append(f"{field}: missing or not a recognised value")

    for field, (low, high) in FREE_NUMERIC_FIELDS.items():
        value = data.get(field)
        try:
            num = float(value)
            if not (low <= num <= high):
                errors.append(f"{field}: must be between {low} and {high}")
        except (TypeError, ValueError):
            errors.append(f"{field}: missing or not a number")

    return errors
