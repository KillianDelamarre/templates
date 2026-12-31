import { Resend } from "resend";
import { site } from "@/config/site";
import { env } from "@/env";

type Email = {
  to: string;
  subject: string;
  text: string;
  action: { label: string; url: string };
};

export async function sendEmail({ to, subject, text, action }: Email) {
  if (env.EMAIL_DELIVERY === "log") {
    console.log(`[email] to ${to}: ${subject}\n${text}\n${action.label}: ${action.url}`);
    return;
  }
  const { error } = await new Resend(env.RESEND_API_KEY).emails.send({
    from: env.EMAIL_FROM,
    to,
    subject,
    text: `${text}\n\n${action.label}: ${action.url}`,
    html: renderHtml({ subject, text, action }),
  });
  if (error) throw new Error(`Email "${subject}" failed: ${error.message}`);
}

function renderHtml({ subject, text, action }: Omit<Email, "to">) {
  return `<!doctype html>
<html lang="en">
  <body style="font-family: system-ui, sans-serif; color: #171717; padding: 32px;">
    <div style="max-width: 480px; margin: 0 auto;">
      <p style="font-weight: 600;">${escape(site.name)}</p>
      <h1 style="font-size: 20px;">${escape(subject)}</h1>
      <p style="line-height: 1.5;">${escape(text)}</p>
      <p style="margin: 24px 0;">
        <a href="${escape(action.url)}" style="background: #171717; color: #fff; padding: 10px 16px; border-radius: 8px; text-decoration: none;">${escape(action.label)}</a>
      </p>
    </div>
  </body>
</html>`;
}

const entities: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const escape = (value: string) => value.replace(/[&<>"']/g, (char) => entities[char]);
