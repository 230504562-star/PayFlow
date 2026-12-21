"""PayFlow — a simplified card payment processing system.

Layers (outer layers depend on inner layers, never the reverse):

    presentation  ->  application  ->  domain
                        |
    infrastructure / security (implement interfaces used by application)
"""
__version__ = "1.0.0"
