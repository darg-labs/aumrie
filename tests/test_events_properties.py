from datetime import datetime, timedelta, timezone

from hypothesis import given
from hypothesis import strategies as st

from aumrie.inventory import Inventory, InventoryEvent, Item, Shelf, apply_events

START = datetime(2026, 1, 1, tzinfo=timezone.utc)
NAMES = st.sampled_from(["rice", "milk", "jam", "bread"])
# Quarter units include fractional takes without introducing rounding noise.
QUANTITIES = st.integers(1, 40).map(lambda n: n / 4)


@st.composite
def inventories(draw):
    stock = draw(st.dictionaries(NAMES, QUANTITIES, min_size=1))
    items = [Item(name=name, quantity=q) for name, q in stock.items()]
    return Inventory(shelves=[Shelf(name="top", items=items)])


@given(
    baseline=inventories(),
    actions=st.lists(st.tuples(st.sampled_from(["take", "put"]), NAMES, QUANTITIES), max_size=20),
)
def test_replay_preserves_baseline_and_orders_events_by_time(baseline, actions):
    before = baseline.model_dump()
    # Distinct timestamps give the same chronology even when the input is reversed.
    events = [
        InventoryEvent(action=action, item=name, quantity=q, ts=START + timedelta(seconds=i))
        for i, (action, name, q) in enumerate(actions)
    ]
    result = apply_events(baseline, events)
    assert result.applied == len(events)
    assert all(item.quantity > 0 for _, item in result.inventory.items())
    assert result == apply_events(baseline, reversed(events))
    assert baseline.model_dump() == before


@given(baseline=inventories(), data=st.data())
def test_put_restores_a_valid_take(baseline, data):
    _, item = data.draw(st.sampled_from(baseline.items()))
    amount = data.draw(st.integers(1, int(item.quantity * 4))) / 4
    events = [
        InventoryEvent(action="take", item=item.name, quantity=amount, ts=START),
        InventoryEvent(
            action="put", item=item.name, quantity=amount, ts=START + timedelta(seconds=1)
        ),
    ]
    remaining = apply_events(baseline, events[:1]).inventory
    restored = apply_events(baseline, events).inventory
    assert sum(i.quantity for _, i in remaining.items() if i.name == item.name) == (
        item.quantity - amount
    )
    assert sum(i.quantity for _, i in restored.items() if i.name == item.name) == item.quantity


@given(baseline=inventories(), amounts=st.lists(QUANTITIES, min_size=1, max_size=12))
def test_each_unknown_take_warns_once(baseline, amounts):
    events = [
        InventoryEvent(action="take", item="fig", quantity=q, ts=START + timedelta(seconds=i))
        for i, q in enumerate(amounts)
    ]
    result = apply_events(baseline, events)
    assert result.inventory == baseline
    assert len(result.warnings) == len(events)
    for event, warning in zip(events, result.warnings):
        assert event.ts.isoformat() in warning
        assert event.item in warning
