# Gear and the dealers

Eight dealers sell gear, one to a district. Each faction also has a quartermaster for those it ranks highly.

    dealers                    who sells, where, and how much of each shelf is open to you
    dealer thumbs              one dealer's shelf
    dealer thumbs buy gad-06   buy from it
    gear                       what you have installed and carry, and what is counting now
    gear use con-01            use up a one-shot, between runs
    use con-02                 use up a run one-shot, jacked in (the coolant can, the trace flare, spare fuses, stay-awake)
    items                      everything you carry, gear last

In the window: City, Dealers. The list shows what you can afford from a seller who will sell to you:
what you carry first, then by kind, twelve to a page. More turns the page.

## What opens a shelf

A dealer sells by your standing with their faction. The front shelf is open to anyone the faction is not hunting.
More comes out at standing 30, and the back room opens at 60. A quartermaster sells by your rank.
A shut back room does not show what is in it.

Some gear changes the price. The Ledger eye takes 5 percent off at every dealer. The Market Ear, in a socket,
takes 10 off at a dealer whose faction you stand 30 or better with. A shelf says so when your gear is working there.

Some gear makes one dealer trust you more than their faction does. The Lantern pole counts for 2 with every
Lantern Market dealer while you carry it. The Deep Racks token, used on the board, counts for 10 with Spare from
then on, once. Neither changes your standing with the faction.

## What a thing does, and when

- Cyberware and wetware work from the day they are installed. One to a body slot. They cost humanity, once,
  and are not taken out again.
- The Signal spine and the Ghostwriter cortex add deck memory (1 and 2). `deck` shows them with the parts.
- The Eel-nerve lattice and the Second heart give what the Reflex and Buffer implants give. One body has one of
  each: whichever you have, the other is marked "(you have this)" and is not sold to you.
- A Premium voucher, handed in on the board (gear use con-09), pays the next week's Brightwater premium. You need
  cover for it to pay.
- A gadget works while you carry it. A second of the same does nothing more.
- A dealer's skill chip goes in the drawer. Socket it with `chrome socket <id>`. It works while it sits in a
  processor socket and burns a charge each job you take.
- A consumable does nothing until you use it. Then it is gone. A deck patch lasts your next run only.
- The Night-shift cortex makes the first action of every run a tick cheaper, and the Noodle-bar special does it
  for your next run (take it on the board: `gear use con-04`). Never below one tick. Waiting first wastes it.
- Four consumables are used inside a run, and the list of moves offers them there. One coolant can, one trace
  flare and one stay-awake a run. Spare fuses mend one integrity for two ticks, as many as you carry, never past
  full. Stay-awake takes a tick off every action that costs more than one, and puts a tick on every action of the
  next run you take.
- Weapons and armour are bought by a crew Gun with their own money.

Each line on a shelf says what the thing does. `gear` ends with what is counting now.
