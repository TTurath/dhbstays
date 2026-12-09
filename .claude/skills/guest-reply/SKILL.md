---
name: guest-reply
description: Drafts a reply to a DHB Stays guest message (email, Airbnb, Booking.com, WhatsApp text pasted in) in the guest's language using only known facts, and saves it as a Gmail draft for the owner to send. Use when a guest asks about booking, check-in, directions, prices or a problem.
argument-hint: "[paste the message, or describe which email]"
---
# Guest reply (draft only)

Message: $ARGUMENTS

1. Find the message: use the pasted text, or search Gmail for the email the owner described. Note the
   language, the booking (channel, ref, unit, dates) and what exactly the guest asks.
2. Look up the answer in `projects/dhb-stays/knowledge.md` and the booking emails. If a needed fact is not
   there, do not guess: write the draft with a clear `[[owner: fill in …]]` placeholder and tell the owner.
3. Write the reply:
   - Same language as the guest (Egyptian Arabic, English, or the guest's language if you are confident).
   - Warm, short, specific: greeting with first name, the answer, the next step, sign-off "DHB Stays".
   - Never confirm prices, discounts, refunds, early check-in or dates the data does not support.
   - For complaints: apologise, say what will happen and when; flag it to the owner.
4. If the message came by email: create a **Gmail draft** replying in the same thread. Otherwise show the
   text ready to paste into Airbnb / Booking.com / WhatsApp.
5. Tell the owner the draft is ready and what (if anything) they must fill in. Never send it yourself.
