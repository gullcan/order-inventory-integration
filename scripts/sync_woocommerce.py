import json

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.integrations.woocommerce_client import (
    WooCommerceAPIError
)

from app.services.woocommerce_sync_service import (
    synchronize_woocommerce,
    SyncError
)


def main():

    try:
        result = synchronize_woocommerce()

        print(json.dumps(result, indent=2))

    except (WooCommerceAPIError, SyncError) as exc:

        print(f"Synchronization failed: {exc}")
        raise SystemExit(1) from None

    except ValidationError as exc:

        print(
            f"External data validation failed: "
            f"{exc.error_count()} error(s)"
        )

        raise SystemExit(1) from None

    except SQLAlchemyError:

        print("Database synchronization failed")
        raise SystemExit(1) from None

    except KeyError:

        print("Required configuration is missing")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()