# Starting points, by the question the reader is asking

Pick the row that matches the question. If none does, ask what the reader wants to be able to do after looking.

| The reader asks | Use | It must show | Leave out |
|---|---|---|---|
| What do we run, and where? | flow, hand-placed, with cloud, region, network frames | Every server, database and store; who reaches each from outside; which frame each sits in | Request order; internal modules |
| What talks to what? | flow with `col` and `row` | The one system in the middle, each client, each outside service, the direction and protocol of each link | Hosting detail |
| What happens when someone does X? | flow with steps in order, one chapter per journey | Each hop in order, who starts it, what is stored, what leaves the system | Parts the journey never touches |
| How do we release a change? | flow with `lanes` (who does it) | Each step, who performs it, the check before it, the way back | Tool internals |
| Where does this data come from and go? | flow with `stages` | Source, each job that moves or changes it, where it rests, who reads it, how often | Request traffic |
| What states can this be in? | lifecycle | The normal path, every way off it, who or what causes each change, which states are final | How the screen looks in each state |
| How is this stored? | tables | The tables in the story, their keys, each relationship with one or many at both ends | Columns that play no part in the story |
| Why was this slow? | waterfall | Each piece of work with start and length, what sat inside what, measured or illustrative | Averages presented as one request |
| What changed? | flow with `--compare` | Added, changed and removed boxes and links, one step per change | Unchanged detail in the steps |

## Choosing a form for a fact

| The fact is | Draw it as |
|---|---|
| A place something runs or is kept | A box, inside the frame that owns it |
| A request, a write, a copy | A line with a one or two word label |
| Something that happens later or on a schedule | A dashed line (`kind: async`) |
| Something that fails or is blocked | A red dashed line (`kind: error`) |
| A rule about who may do it, or a condition | The step's text, and the box's purpose |
| A number | The box's sub line, with `evidence` saying measured or illustrative |
| Something not confirmed | The word "unverified" in the sub line or purpose; never a confident line |
