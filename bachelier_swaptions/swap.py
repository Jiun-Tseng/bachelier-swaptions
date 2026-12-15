"""Plain vanilla interest-rate swap: one side pays fixed, the other floating."""
from __future__ import annotations

from dataclasses import dataclass

from .curve import YieldCurve


@dataclass
class Swap:
    notional: float
    fixed_rate: float          # decimal
    start: float               # years from today
    end: float                 # years from today
    pay_fixed: bool = True     # True = "payer": gains when rates rise
    freq: int = 1

    def value(self, curve: YieldCurve) -> float:
        """Present value in dollars.

        Floating leg is worth N * (DF(start) - DF(end)); fixed leg is N * K * annuity.
        """
        floating = curve.df(self.start) - curve.df(self.end)
        fixed = self.fixed_rate * curve.annuity(self.start, self.end, self.freq)
        sign = 1.0 if self.pay_fixed else -1.0
        return float(sign * self.notional * (floating - fixed))

    def dv01(self, curve: YieldCurve) -> float:
        """Dollar change in value if every rate rises by 1 bp (0.01%)."""
        up = self.value(curve.bumped(+0.5))
        down = self.value(curve.bumped(-0.5))
        return up - down
