"""What gets built, named once.

Two slides list this: the board, which gives each side a column of its own,
and the partnership slide, which runs the same list down its margin at a size
meant to be weighed rather than read. Keeping it here means they cannot drift
apart.
"""

ADS = ['Market positioning &amp; messaging', 'Offer development', 'Ad scripts',
       'Creative format instructions', 'Account setup', 'Campaigns', 'Pixels',
       'Tracking', 'Launch preparation', 'Testing', 'Optimization']

FUNNEL = [
    ('The page', ['VSL landing page', 'VSL script']),
    ('The booking', ['Application', 'Booking automations']),
    ('The thank you page', ['Thank you page setup', 'Thank you video',
                            'FAQ videos', 'More sales assets']),
    ('The post booking process', ['15 to 20 long form pre call emails',
                                  'Pre call SMS sequences', 'Pre call sales assets',
                                  'Pre call videos']),
    ('The tech', ['Entire tech integrations', 'All the automations',
                  'Every tool connected', 'Nothing for you to worry about']),
]

SALES = ['Sales team recruiting', 'Sales team training']

FUNNEL_FLAT = [x for _, xs in FUNNEL for x in xs]
