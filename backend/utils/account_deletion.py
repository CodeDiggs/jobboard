"""Delete an account on request, as the privacy notice promises (by email, within 30 days).

Run ``flask --app app delete-account person@example.com`` to see what would be removed, then
add ``--yes`` to delete it. Job seekers lose their profile résumé, the application copies held
for employers, their employer-site list, the signup record and sign-in history. An employer
account with no purchases is removed too. An employer with purchases is refused: billing records
must be kept for tax, so close those placements and handle the request by hand.
"""
import click
from flask.cli import with_appcontext

from extensions import db
from models import (AccountAccess, AccountActivity, AccountResidence, AccountTerms, ApplicantResume, ApplicationHandoff,
                    EmployerBillingCustomer, JobApplication, Placement, User)

PERSONAL = (ApplicantResume.owner_id, JobApplication.applicant_id, ApplicationHandoff.applicant_id,
            AccountActivity.user_id, AccountTerms.user_id, AccountResidence.user_id, AccountAccess.user_id, EmployerBillingCustomer.owner_id)


def account_rows(user_id):
    """Rows tied to one account, by table."""
    return {column.class_.__tablename__: db.session.scalar(db.select(db.func.count()).where(column == user_id))
            for column in PERSONAL}


def delete_account_rows(user):
    if db.session.scalar(db.select(db.func.count()).select_from(Placement).where(Placement.owner_id == user.id)):
        raise click.ClickException("This employer has placements. Billing records must be kept; handle it by hand.")
    for column in PERSONAL:
        db.session.execute(db.delete(column.class_).where(column == user.id))
    db.session.delete(user)
    db.session.commit()


@click.command("delete-account")
@click.argument("email")
@click.option("--yes", is_flag=True, help="Delete the account. Without it, only show what would be removed.")
@with_appcontext
def delete_account(email, yes):
    """Delete one account and the personal data tied to it."""
    user = db.session.scalar(db.select(User).where(db.func.lower(User.email) == email.strip().lower()))
    if user is None:
        raise click.ClickException("No account uses that email address.")
    rows = account_rows(user.id)
    click.echo(f"role={user.role}")
    for table, count in rows.items():
        click.echo(f"{table}={count}")
    if not yes:
        click.echo("Nothing deleted. Add --yes to delete this account.")
        return
    delete_account_rows(user)
    click.echo("account_deleted=1")
