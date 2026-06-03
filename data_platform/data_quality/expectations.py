import great_expectations as ge

# Initialize Great Expectations Data Context
context = ge.get_context()

# Create an Expectation Suite for Attendance Fact Table
suite = context.add_or_update_expectation_suite("attendance_data_quality")

# Sample expectations for Fact Attendance
# 1. Expect user_id to not be null
# 2. Expect duration_minutes to be >= 0 and <= 1440 (24 hours)
# 3. Expect status to be in set ['present', 'absent', 'late', 'half-day']

print("Configuring Expectations for Fact Attendance...")

# Since we don't have a live DB connection in this script, this is a conceptual blueprint
# In production, you would attach a Validator to a Batch Request

# validator.expect_column_values_to_not_be_null(column="user_id")
# validator.expect_column_values_to_be_between(column="duration_minutes", min_value=0, max_value=1440)
# validator.expect_column_values_to_be_in_set(column="status", value_set=['present', 'absent', 'late', 'half-day'])

# Create an Expectation Suite for Recognition Events
suite_events = context.add_or_update_expectation_suite("recognition_events_quality")

# 1. Confidence should be between 0.0 and 1.0
# 2. Processing time should not exceed 5000ms
# validator.expect_column_values_to_be_between(column="confidence", min_value=0.0, max_value=1.0)
# validator.expect_column_values_to_be_between(column="processing_time_ms", min_value=0, max_value=5000)

print("Data Quality Framework Configured Successfully.")
