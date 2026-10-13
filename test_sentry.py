import sentry_sdk
sentry_sdk.init(
    dsn="https://bc2da717aeef1559e61924bb06216d6d@o4512049724129280.ingest.us.sentry.io/4512049762205696",
    send_default_pii=True,
)

# Force an error
print("Sending to Sentry...")
result = 1 / 0


