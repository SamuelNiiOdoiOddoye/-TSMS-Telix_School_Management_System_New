# Synthetic demo materials

The repository includes [`synthetic_payment_statement.csv`](../../test_files/synthetic_payment_statement.csv), containing non-production payment candidates for statement-review demonstrations, plus a [synthetic payment receipt](synthetic-payment-receipt.md) and [synthetic attendance summary](synthetic-attendance-summary.md).

For the school-local backend demo, create disposable credentials at runtime:

```bash
python backend/manage.py bootstrap_demo_school --password "choose-a-disposable-password"
```

The command creates `admin@demo.invalid` in a synthetic school and never stores
the password in source control. Use a disposable password and delete the demo
school after acceptance testing.
