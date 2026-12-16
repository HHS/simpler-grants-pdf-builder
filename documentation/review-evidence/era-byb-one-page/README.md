# Portrait eRA BYB spacing

These synthetic local print captures use the SAMHSA portrait theme and the
**BYB page with eRA** setting. They show the same generated eRA registration
content and keyboard callout before and after removing the eRA page's 80px
top padding. The change applies only to `section.before-you-begin--era` in the
portrait stylesheet.

| Before | After |
| --- | --- |
| ![Before: the eRA BYB page begins after 80px of top padding](before.png) | ![After: the eRA BYB page starts at the portrait page's normal top boundary, leaving room for the keyboard callout](after.png) |

The captures were rendered through local Chrome print media from equivalent
synthetic records. The reported SAMHSA production preview is the motivating
case: its final keyboard callout was alone on the following PDF page. Local
Chrome pagination did not reproduce that provider-specific overflow, so these
images demonstrate the recovered vertical space rather than claiming a
production PDF verification.
