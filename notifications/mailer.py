"""
mailer.py

Sends email notifications for newly added tenders.
"""
from collections import defaultdict
import html as html_lib
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from utils.status import parse_date, format_display_date

from config import (
    EMAIL_SENDER,
    EMAIL_PASSWORD,
    EMAIL_RECEIVER,
    SMTP_SERVER,
    SMTP_PORT,
    logger,
)


class TenderMailer:

    def __init__(self):

        self.sender = EMAIL_SENDER
        self.password = EMAIL_PASSWORD

        self.receivers = [
            email.strip()
            for email in EMAIL_RECEIVER.split(",")
            if email.strip()
        ]

    # --------------------------------------------------------

    def build_html(self, tenders):

        from collections import defaultdict
        from datetime import datetime

        grouped = defaultdict(list)

        # --------------------------------------------------
        # Group matched tenders by source
        # --------------------------------------------------

        for tender in tenders:

            grouped[
                tender.get("Source", "Unknown")
            ].append(tender)

        # --------------------------------------------------
        # Start HTML
        # --------------------------------------------------

        html = """
        <h3 style="
            color:#2F5597;
            font-family:Arial, sans-serif;
            margin-top:20px;
            margin-bottom:10px;
        ">
            Matching Tender Details
        </h3>
        """

        today = datetime.now().date()

        # ==================================================
        # GROUP BY SOURCE
        # ==================================================

        for source, source_tenders in grouped.items():

            show_issued_by = (
                source in {"GeM Portal", "eProcure Portal (CPPP)", "eTenders Portal"}
                or any(k in source.lower() for k in ["gem", "eprocure", "etender"])
            )
            issued_by_th = "<th>\n                        Issued By\n                    </th>" if show_issued_by else ""

            html += f"""

            <h3 style="
                background:#2F5597;
                color:white;
                padding:10px;
                border-radius:4px;
                margin-top:20px;
                margin-bottom:8px;
                font-family:Arial, sans-serif;
            ">

                🏢 {source}

                &nbsp;

                <span style="
                    background:white;
                    color:#2F5597;
                    padding:3px 8px;
                    border-radius:12px;
                    font-size:12px;
                    font-weight:bold;
                ">

                    {len(source_tenders)} Tender(s)

                </span>

            </h3>


            <table border="1"
                cellspacing="0"
                cellpadding="6"
                style="
                    border-collapse:collapse;
                    width:100%;
                    margin-bottom:25px;
                    font-family:Arial, sans-serif;
                    font-size:13px;
                ">

                <tr style="background:#D9EAD3;">

                    <th>
                        Tender Number
                    </th>

                    <th>
                        Tender Title
                    </th>

                    <th>
                        Keyword
                    </th>

                    {issued_by_th}

                    <th>
                        Publishing Date
                    </th>

                    <th>
                        Closing Date
                    </th>

                    <th>
                        Days Left
                    </th>

                    <th>
                        Tender Document
                    </th>

                    <th>
                        Corrigendum
                    </th>

                </tr>

            """

            # ==================================================
            # EACH MATCHED TENDER
            # ==================================================

            for tender in source_tenders:

                issued_by_val = tender.get("Issued By") or tender.get("Unit Name") or "-"
                issued_by_td = f"""<td>
                        {issued_by_val}
                    </td>""" if show_issued_by else ""

                # --------------------------------------------------
                # Get closing date
                # --------------------------------------------------

                closing_date = tender.get(
                    "Closing Date",
                    ""
                )

                if closing_date:

                    closing_date = closing_date.strip()

                else:

                    closing_date = ""

                # --------------------------------------------------
                # Parse closing date and calculate days left
                # --------------------------------------------------

                closing = parse_date(closing_date)

                days_left = (
                    closing.date() - today
                ).days if closing else None

                # --------------------------------------------------
                # Days Left HTML
                # --------------------------------------------------

                if days_left is None:

                    days_left_html = """
                    <span style="
                        color:#777;
                        font-weight:bold;
                    ">
                        -
                    </span>
                    """

                elif days_left < 0:

                    days_left_html = """
                    <span style="
                        color:#C00000;
                        font-weight:bold;
                    ">
                        Expired
                    </span>
                    """

                elif days_left == 0:

                    days_left_html = """
                    <span style="
                        color:#C00000;
                        font-weight:bold;
                    ">
                        Today
                    </span>
                    """

                elif days_left <= 3:

                    days_left_html = f"""
                    <span style="
                        color:#C00000;
                        font-weight:bold;
                    ">
                        {days_left} day(s)
                    </span>
                    """

                elif days_left <= 7:

                    days_left_html = f"""
                    <span style="
                        color:#E69138;
                        font-weight:bold;
                    ">
                        {days_left} day(s)
                    </span>
                    """

                else:

                    days_left_html = f"""
                    <span style="
                        color:green;
                        font-weight:bold;
                    ">
                        {days_left} day(s)
                    </span>
                    """

                # --------------------------------------------------
                # Tender Document
                # --------------------------------------------------

                tender_doc = "-"

                tender_document_url = tender.get(
                    "Tender Document URL",
                    ""
                )

                if tender_document_url:

                    tender_doc = f"""
                    <a
                        href="{tender_document_url}"
                        target="_blank"
                        style="
                            color:#1155CC;
                            text-decoration:none;
                            font-weight:bold;
                        "
                    >
                        Download
                    </a>
                    """

                # --------------------------------------------------
                # Corrigendum
                # --------------------------------------------------

                corrigendum = "-"

                corrigendum_url = tender.get(
                    "Corrigendum URL",
                    ""
                )

                if corrigendum_url:

                    corrigendum = f"""
                    <a
                        href="{corrigendum_url}"
                        target="_blank"
                        style="
                            color:#1155CC;
                            text-decoration:none;
                            font-weight:bold;
                        "
                    >
                        View
                    </a>
                    """

                # --------------------------------------------------
                # Tender Row
                # --------------------------------------------------

                html += f"""

                <tr>

                    <td>
                        {tender.get(
                            "Tender Number",
                            ""
                        )}
                    </td>

                    <td>
                        {tender.get(
                            "Tender Title",
                            ""
                        )}
                    </td>

                    <td>
                        <b>
                            {tender.get(
                                "Matched Keyword",
                                "-"
                            )}
                        </b>
                    </td>

                    {issued_by_td}

                    <td>
                        {format_display_date(tender.get(
                            "Publishing Date",
                            ""
                        ))}

                    </td>

                    <td>
                        {format_display_date(tender.get(
                            "Closing Date",
                            ""
                        ))}

                    </td>

                    <td align="center">

                        {days_left_html}

                    </td>

                    <td align="center">

                        {tender_doc}

                    </td>

                    <td align="center">

                        {corrigendum}

                    </td>

                </tr>

                """

            # --------------------------------------------------
            # Close source table
            # --------------------------------------------------

            html += """

            </table>

            """

        # --------------------------------------------------
        # Return only tender HTML
        # --------------------------------------------------

        return html

    # --------------------------------------------------------

    # --------------------------------------------------------
    # Corrigendum Table Builder
    # --------------------------------------------------------

    def build_corrigendum_html(self, corrigenda):
        if not corrigenda:
            return ""

        from collections import defaultdict
        from datetime import datetime
        import re

        today = datetime.now().date()

        grouped_corrs = defaultdict(list)
        for t in corrigenda:
            grouped_corrs[t.get("Source", "Unknown")].append(t)

        html = f"""
        <h3 style="
            color:#C00000;
            font-family:Arial, sans-serif;
            margin-top:25px;
            margin-bottom:10px;
        ">
            🚨 Corrigendum
            &nbsp;
            <span style="
                background:#C00000;
                color:white;
                padding:3px 8px;
                border-radius:12px;
                font-size:12px;
                font-weight:bold;
            ">
                {len(corrigenda)} Update(s)
            </span>
        </h3>
        """

        for source, source_corrs in grouped_corrs.items():

            show_issued_by = (
                source in {"GeM Portal", "eProcure Portal (CPPP)", "eTenders Portal"}
                or any(k in source.lower() for k in ["gem", "eprocure", "etender"])
            )
            issued_by_th = "<th>\n                        Issued By\n                    </th>" if show_issued_by else ""

            html += f"""
            <h3 style="
                background:#C00000;
                color:white;
                padding:10px;
                border-radius:4px;
                margin-top:20px;
                margin-bottom:8px;
                font-family:Arial, sans-serif;
            ">
                🏢 {source}
                &nbsp;
                <span style="
                    background:white;
                    color:#C00000;
                    padding:3px 8px;
                    border-radius:12px;
                    font-size:12px;
                    font-weight:bold;
                ">
                    {len(source_corrs)} Update(s)
                </span>
            </h3>

            <table border="1"
                cellspacing="0"
                cellpadding="6"
                style="
                    border-collapse:collapse;
                    width:100%;
                    margin-bottom:25px;
                    font-family:Arial, sans-serif;
                    font-size:13px;
                ">
                <tr style="background:#FADBD8;">
                    <th>Tender Number</th>
                    <th>Tender Title</th>
                    <th>Keyword</th>
                    {issued_by_th}
                    <th>What Changed</th>
                    <th>Previous Closing Date</th>
                    <th>New Closing Date</th>
                    <th>Days Left</th>
                    <th>Tender Document</th>
                    <th>Corrigendum</th>
                </tr>
            """

            for t in source_corrs:
                closing_str = t.get("New Closing Date") or t.get("Closing Date", "")
                closing_dt = parse_date(closing_str)
                days_left = (closing_dt.date() - today).days if closing_dt else None

                if days_left is None:
                    days_left_html = '<span style="color:#777;font-weight:bold;">-</span>'
                elif days_left < 0:
                    days_left_html = '<span style="color:#C00000;font-weight:bold;">Expired</span>'
                elif days_left <= 3:
                    days_left_html = f'<span style="color:#C00000;font-weight:bold;">{days_left} day(s)</span>'
                elif days_left <= 7:
                    days_left_html = f'<span style="color:#E69138;font-weight:bold;">{days_left} day(s)</span>'
                else:
                    days_left_html = f'<span style="color:green;font-weight:bold;">{days_left} day(s)</span>'

                corr_url = t.get("Corrigendum URL", "")
                if corr_url:
                    corr_doc_html = f'<a href="{corr_url}" target="_blank" style="color:#C00000;text-decoration:none;font-weight:bold;">Download</a>'
                else:
                    corr_doc_html = t.get("Corrigendum") or "Notice"

                doc_url = t.get("Tender Document URL", "")
                if doc_url:
                    tender_doc_html = f'<a href="{doc_url}" target="_blank" style="color:#1155CC;text-decoration:none;font-weight:bold;">Download</a>'
                else:
                    tender_doc_html = "-"

                raw_change = t.get("Change Details") or "Corrigendum Published"
                # Remove any (+X days) or (-X days) pattern
                change_details = re.sub(r"\s*\([+-]?\d+\s*days?\)", "", raw_change, flags=re.IGNORECASE).strip()

                issued_by_val = t.get("Issued By") or t.get("Unit Name") or "-"
                issued_by_td = f"""<td>
                        {issued_by_val}
                    </td>""" if show_issued_by else ""

                html += f"""
                <tr>
                    <td><b>{t.get("Tender Number", "")}</b></td>
                    <td>{t.get("Tender Title", "")}</td>
                    <td><b>{t.get("Matched Keyword", "-")}</b></td>
                    {issued_by_td}
                    <td><span style="color:#C00000;font-weight:bold;">{change_details}</span></td>
                    <td>{format_display_date(t.get("Previous Closing Date", "-"))}</td>
                    <td><b style="color:green;">{format_display_date(t.get("New Closing Date", t.get("Closing Date", "")))}</b></td>
                    <td align="center">{days_left_html}</td>
                    <td align="center">{tender_doc_html}</td>
                    <td align="center">{corr_doc_html}</td>
                </tr>
                """

            html += "</table><br/>"

        return html

    def send_health_report(self, summary):

        try:

            message = MIMEMultipart("alternative")

            message["Subject"] = (
                "✅ Tender Monitor | Daily Scan Completed (No Matches)"
            )

            message["From"] = self.sender

            message["To"] = ", ".join(self.receivers)

            html = f"""
            <html>

            <body style="font-family:Arial, sans-serif;">

                <h2 style="color:#2F5597;">
                    ✅ Daily Health Report
                </h2>

                <p>
                    The tender monitoring process completed successfully.
                    No tenders matched the configured keywords.
                </p>

                <table border="1"
                    cellspacing="0"
                    cellpadding="8"
                    style="
                        border-collapse:collapse;
                        width:60%;
                        font-size:14px;
                    ">

                    <tr style="background:#D9EAD3;">
                        <th align="left">Metric</th>
                        <th align="left">Value</th>
                    </tr>

                    <tr>
                        <th align="left">Total Websites</th>
                        <td>{summary["total_websites"]}</td>
                    </tr>

                    <tr>
                        <th align="left">Active Tenders</th>
                        <td>{summary["active_tenders"]}</td>
                    </tr>

                    <tr>
                        <th align="left">Existing Tenders</th>
                        <td>{summary["existing_tenders"]}</td>
                    </tr>

                    <tr>
                        <th align="left">New Tenders</th>
                        <td>{summary["new_tenders"]}</td>
                    </tr>

                </table>

                <br>

                <p style="color:green;">
                    ✔ Monitoring system is operating normally.
                </p>

                <hr>

                <p style="font-size:12px;color:gray;">

                    This is an automated email generated by the
                    <b>Tender Monitoring System</b>.

                </p>

            </body>

            </html>
            """

            message.attach(
                MIMEText(html, "html")
            )

            server = smtplib.SMTP(
                SMTP_SERVER,
                SMTP_PORT
            )

            server.starttls()

            server.login(
                self.sender,
                self.password
            )

            server.sendmail(
                self.sender,
                self.receivers,
                message.as_string()
            )

            server.quit()

            logger.info(
                "Health report sent successfully."
            )

            print(
                "Health report sent successfully."
            )

        except Exception as e:

            logger.exception(e)

            print(
                f"Health report email failed: {e}"
            )


    def send_email(self, tenders, summary, corrigenda=None):

        corrigenda = corrigenda or []
        tenders = tenders or []

        if not tenders and not corrigenda:

            logger.info(
                "No keyword matched tenders or corrigenda."
            )

            print(
                "No email sent."
            )

            return

        try:

            message = MIMEMultipart("alternative")

            if corrigenda and tenders:
                subject = f"🚨 Tender Alert ({len(tenders)} New, {len(corrigenda)} Corrigenda/Extensions)"
            elif corrigenda:
                subject = f"🚨 Corrigendum Alert ({len(corrigenda)} Tender Revisions/Extensions)"
            else:
                subject = f"🚨 SPMCIL Tender Alert ({len(tenders)} Matching Tender(s))"

            message["Subject"] = subject

            message["From"] = self.sender

            message["To"] = ", ".join(
                self.receivers
            )

            # --------------------------------------------------
            # Summary section
            # --------------------------------------------------

            summary_html = f"""
            <h2 style="color:#C00000;">
                🚨 Tender Alert
            </h2>

            <p>
                New keyword-matching tenders have been detected.
            </p>

            <table border="1"
                cellspacing="0"
                cellpadding="8"
                style="
                    border-collapse:collapse;
                    width:60%;
                    font-size:14px;
                ">

                <tr style="background:#F4CCCC;">

                    <th align="left">
                        Metric
                    </th>

                    <th align="left">
                        Value
                    </th>

                </tr>

                <tr>

                    <th align="left">
                        Total Websites
                    </th>

                    <td>
                        {summary["total_websites"]}
                    </td>

                </tr>

                <tr>

                    <th align="left">
                        Total New Tenders
                    </th>

                    <td>
                        {summary["new_tenders"]}
                    </td>

                </tr>
                <tr>

                    <th align="left">
                        Corrigendum
                    </th>

                    <td style="color:#C00000; font-weight:bold;">
                        {summary.get("corrigenda_count", len(corrigenda))}
                    </td>

                </tr>
                <tr>

                    <th align="left">
                        Total Active Tenders
                    </th>

                    <td>
                        {summary["active_tenders"]}
                    </td>

                </tr>

                <tr>

                    <th align="left">
                        Matched Keywords
                    </th>

                    <td>
                        {summary["keyword_matches"]}
                    </td>

                </tr>

                <tr>

                    <th align="left">
                        Existing Tenders
                    </th>

                    <td>
                        {summary["existing_tenders"]}
                    </td>

                </tr>

            </table>

            <br>

            <hr>
            """

            # --------------------------------------------------
            # Existing tender table
            # --------------------------------------------------

            corr_html = self.build_corrigendum_html(corrigenda) if corrigenda else ""
            tender_html = self.build_html(tenders) if tenders else ""

            html = f"""
            <html>

            <body style="font-family:Arial, sans-serif;">

                {summary_html}

                {corr_html}

                {tender_html}

            </body>

            </html>
            """

            message.attach(
                MIMEText(html, "html")
            )

            server = smtplib.SMTP(
                SMTP_SERVER,
                SMTP_PORT
            )

            server.starttls()

            server.login(
                self.sender,
                self.password
            )

            server.sendmail(
                self.sender,
                self.receivers,
                message.as_string()
            )

            server.quit()

            logger.info(
                "Tender alert email sent successfully."
            )

            print(
                "Tender alert email sent successfully."
            )

        except Exception as e:

            logger.exception(e)

            print(
                f"Tender alert email failed: {e}"
            )

    def send_portal_issues_email(self, failed_portals):
        """Send a separate alert email listing only portals that were closed or had server issues."""
        if not failed_portals:
            return

        try:
            message = MIMEMultipart("alternative")
            message["Subject"] = (
                f"⚠️ Portal Alert | {len(failed_portals)} Tender Portal(s) Unavailable / Server Issue"
            )
            message["From"] = self.sender
            message["To"] = ", ".join(self.receivers)

            rows_html = ""
            for idx, portal in enumerate(failed_portals, start=1):
                name = html_lib.escape(str(portal.get("name", "Unknown Portal")))
                url = html_lib.escape(str(portal.get("url", "")))
                error_type = html_lib.escape(str(portal.get("error_type", "Error")))
                error_msg = html_lib.escape(str(portal.get("error", "Unable to fetch tenders")))

                url_cell = (
                    f'<a href="{url}" target="_blank" style="color:#1155CC;">{url}</a>'
                    if url
                    else "-"
                )

                rows_html += f"""
                <tr>
                    <td align="center">{idx}</td>
                    <td><b>{name}</b></td>
                    <td>{url_cell}</td>
                    <td style="color:#B45309;"><b>{error_type}:</b> {error_msg}</td>
                </tr>
                """

            html = f"""
            <html>

            <body style="font-family:Arial, sans-serif;">

                <h2 style="color:#D97706;">
                    ⚠️ Portal Unavailable / Server Issue Alert
                </h2>

                <p>
                    The following tender portal(s) appear to be closed, under maintenance,
                    or experiencing server issues. Tenders could not be fetched from them during this scan:
                </p>

                <table border="1"
                    cellspacing="0"
                    cellpadding="8"
                    style="
                        border-collapse:collapse;
                        width:100%;
                        font-size:14px;
                    ">

                    <tr style="background:#FEF3C7;">
                        <th align="center" style="width:5%;">#</th>
                        <th align="left" style="width:22%;">Portal Name</th>
                        <th align="left" style="width:33%;">Portal URL</th>
                        <th align="left" style="width:40%;">Issue Details</th>
                    </tr>

                    {rows_html}

                </table>

                <br>

                <hr>

                <p style="font-size:12px;color:gray;">
                    This is an automated email generated by the
                    <b>Tender Monitoring System</b> (Cloud Run).
                </p>

            </body>

            </html>
            """

            message.attach(MIMEText(html, "html"))

            server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
            server.starttls()
            server.login(self.sender, self.password)
            server.sendmail(self.sender, self.receivers, message.as_string())
            server.quit()

            logger.info(
                f"Portal issue alert email sent for {len(failed_portals)} portal(s)."
            )
            print(
                f"Portal issue alert email sent for {len(failed_portals)} portal(s)."
            )

        except Exception as e:
            logger.exception(e)
            print(f"Portal issue alert email failed: {e}")