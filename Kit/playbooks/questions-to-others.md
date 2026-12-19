# Questions to others: in plain language, and in an editable PDF

**Purpose.** A question put to anyone outside the assistant's own work (the lead, a colleague, the author of the model
being rebuilt, a reviewer, a co-author) is understood on one reading and answered in one line. This page says how a set
of questions is written, how a colleague answers it in the PDF itself, and what is done when it comes back.

## The rule

1. **Plain language, for every reader, at all times.** The standard is the one the forms already have
   (`AGENTS.md`, "How to write to people": an entry in three plain parts). A question says **what the model or the files
   do**, with a number from a run or a file, and then **what is asked**, one thing to a question. It uses the words the
   reader uses. No finding number, no name from the code, no file name, no line number and no bracketed annotation stands
   in it; those go in a technical version of the same questions, kept for the project's record and for the colleague who
   wants to find a point in the files.
2. **Questions to a colleague are sent as an editable PDF.** A colleague who is asked to fill something in answers in the
   PDF itself: a box under each question, their name and the date at the top. They save it and send it back. A set of
   questions is not sent as a Markdown page, a Word file or a long email to be answered line by line.

## Writing the questions

1. **Write the technical version first**, as the work goes: each question with its finding number, the names in the files
   and the values, so that nothing is lost. It is a page of the project's record and is sent only if the colleague
   asks for it, or beside the plain version, to be read only.
2. **Write the plain version from the starter** `templates/questions-plain.md`, with a script (in `reports/scripts/`) that
   reads every number from a file and stops if it cannot (`AGENTS.md`, "Numbers in text come from files"). Keep the
   numbering of the technical version, so that an answer to either applies. Put at the top how to answer ("one line is
   enough"), a short list of the questions that matter most for the results, and the few words the reader may not know. Say
   which questions are linked. Put points kept for information at the end, not in the middle of the list.
3. **Check it:** `python tools/fillable_pdf.py check QUESTIONS.md` refuses a page with a name from the code, a file name,
   backticks, a line number or an annotation such as "(Finding 12)". Then read each question as someone who has never seen
   the code: could they answer from the question alone? Where the answers could change results, have a fresh session on
   another AI model read the questions before they are sent (`playbooks/review.md`, "When a second AI reviews, and how"; the brief is "Reviewing a page the
   lead signs or decides on"), and keep its record in `reports/review/`.

## The editable PDF

`python tools/fillable_pdf.py make QUESTIONS.md --out FILE.pdf --return-to ADDRESS --form-id ID` writes the PDF: the
introduction, a box for the name and the date, each question with a box under it (a long question gets a bigger one),
and a hidden form id. It needs `reportlab` and `pypdf` (`templates/requirements.txt`). Check its layout (every box on its
question's page, inside the margins) without opening a picture (`AGENTS.md`, "Looking at a picture can end the session").

The email that carries it says in two sentences: type the answer in the box under each question, save the PDF and send it
back; if the reader will not let you type, reply by email and number each answer. A PDF reader that fills in forms is
Preview, Adobe Acrobat Reader or a web browser; a mail program's preview often is not.

## When it comes back

1. `python tools/fillable_pdf.py read RETURNED.pdf --questions QUESTIONS.md --form-id ID` keeps the returned PDF unchanged
   in `reports/answers-from-others/`, writes the answers as a table and a page, names the questions left blank, and stops
   if the PDF is not this form. An answer sent by email is typed into the same table by the assistant, as the colleague's
   words.
2. Enter in the log (`python tools/log.py note "..."`) who answered, when, and how many questions.
3. **The answers are not written into the record by the tool.** Each answer that bears on a decision goes to the lead in a
   form, with what it would change; a change goes through the gate it belongs to, and the later gates are marked for
   review (`AGENTS.md`, "Forms open in the lead's browser"). Where a colleague's answer disagrees with a source or with
   an earlier decision, do not choose (`AGENTS.md`, "Where sources disagree, do not choose").

## A set that has already been sent

If a set went out in a form that is hard to follow, write the plain version with the same numbers and send it with a short
note: that the questions are the same and numbered the same, so that an answer to either applies, and which numbers (if
any) now differ because they are read from a file. Never renumber.

## The lead provides

Who the questions go to, and the address the answers come back to. Nothing is sent by the assistant; the lead sends the
email.
