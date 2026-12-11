"use client";

import { Fragment } from "react";
import { normalizeWhatsAppPhone } from "@/lib/whatsapp";

const TOKEN_REGEX = /((?:https?:\/\/|wa\.me\/)[^\s]+|\+?\d[\d\s().-]{6,}\d)/g;

function isPhoneToken(token: string): boolean {
  return /^\+?\d[\d\s().-]*\d$/.test(token);
}

interface MessageTextProps {
  body: string;
}

/**
 * Affiche un message en transformant les URL et les numéros de téléphone en
 * liens cliquables. Les numéros WhatsApp ouvrent directement wa.me.
 */
export function MessageText({ body }: MessageTextProps) {
  if (!body) return null;

  const parts = body.split(TOKEN_REGEX).filter((part) => part !== "");

  return (
    <>
      {parts.map((part, index) => {
        if (/^(?:https?:\/\/|wa\.me\/)/.test(part)) {
          const href = part.startsWith("http") ? part : `https://${part}`;
          return (
            <a
              key={`url-${index}`}
              href={href}
              target="_blank"
              rel="noopener noreferrer nofollow"
              className="chat-link"
            >
              {part}
            </a>
          );
        }

        if (isPhoneToken(part) && normalizeWhatsAppPhone(part).length >= 8) {
          return (
            <a
              key={`tel-${index}`}
              href={`https://wa.me/${normalizeWhatsAppPhone(part)}`}
              target="_blank"
              rel="noopener noreferrer nofollow"
              className="chat-whatsapp"
              title="Ouvrir la discussion WhatsApp"
            >
              {part}
            </a>
          );
        }

        return <Fragment key={`text-${index}`}>{part}</Fragment>;
      })}
    </>
  );
}
