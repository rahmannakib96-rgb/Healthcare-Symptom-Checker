# Knowledge base

Everything in this folder is what the assistant is allowed to answer from.
`retriever.py` reads every `.txt` and `.pdf` file here at startup, so adding a
file is all it takes to teach the app a new topic.

## Bundled topics

| File | Topic |
| --- | --- |
| `burns.txt` | Burns and scalds |
| `choking.txt` | Choking (back blows, abdominal thrusts) |
| `cuts.txt` | Cuts, scrapes and bleeding |
| `fever.txt` | Fever in children and adults |
| `fracture.txt` | Suspected fracture or sprain |
| `headache.txt` | Tension headache and migraine |

## File format

Two layouts are in use, and both work.

**Short record** (`fracture.txt`, `headache.txt`): a `keywords:` line, then
`Issue:`, `First Aid:` and `Seek Help:` lines. The `keywords:` line is what
`retriever.py` scores first, so put the words a user is likely to type there.

```text
keywords: headache, head pain, migraine, throbbing

Issue: Tension headache or migraine.
First Aid: Rest in a quiet, dark room...
Seek Help: Sudden severe headache unlike any you have had before...
```

**Longer record** (`burns.txt`, `choking.txt`, `cuts.txt`, `fever.txt`): a title
line, then `Immediate Steps:` and `When to seek help:` bullet lists. These have
no `keywords:` line, so they are matched on word overlap with the question
alone. Adding a `keywords:` line to them would improve how often they are
picked.

Keep one topic per file. Content is split into windows of four lines, so keep
each step on its own line and keep related lines together.

## Why there are no PDFs here

The original project also carried three large reference PDFs: an American Red
Cross first aid manual, a WHO participant workbook and a WHO policy brief,
about 22 MB in total. They are third-party copyrighted publications, so they
are not redistributed in this repository and `data/*.pdf` is listed in
`.gitignore`.

Drop your own PDFs in this folder if you want a wider reference set; the loader
will pick them up on the next start. Be aware that a few hundred pages of dense
reference text tend to outrank the short topic files on keyword overlap, which
makes answers less focused, not more.
