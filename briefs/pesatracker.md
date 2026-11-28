# Mission: PesaTracker as a new Kenyan user

Read `AGENT_BRIEF.md` first: its tools, rules and final report all apply. This brief replaces
its "What to check" section, and replaces your persona's `goal` (keep its patience, skills and settings).

The app is PesaTracker (com.bunisystems.pesatracker): it reads M-Pesa and bank SMS from the phone's
inbox and turns them into a ledger with categories, budgets, loans/Fuliza and reports. The inbox
already holds a few hundred real-looking (masked) M-Pesa, KCB, NCBA and Equity SMS. Names in them
are fake, so don't report them. Amounts are in KES. This is a debug build, so the ads are Google test
ads: never tap an ad.

Your goal: you just installed the app to understand where your money goes this month.

## What to check
1. Onboarding to the main screen. SMS permission is already granted. Skip Google sign-in and
   cloud backup if you can; don't sign in with a real account.
2. Does the first scan finish, and do Home's balance and this month's money in/out look plausible
   next to the SMS? Open a few transactions and compare each one with its SMS (the transaction
   screen shows it): amount, direction (+ green for money in, − red for money out), fee, the
   other party, and the date.
3. Fuliza and loans: is a Fuliza draw shown as a loan, not as spending?
4. Categories: change the category of one transaction. Create a budget for one category and see
   whether it shows that category's spending.
5. Transactions tab: search, the filters, and the empty state of a filter that matches nothing.
6. Reports: does the month's total match Home?
7. Layout on THIS device and at THIS text size, as in AGENT_BRIEF.md, plus amounts cut off or
   wrapped mid-number.

Report a wrong figure as major, with the SMS text and the figure the app shows side by side.
