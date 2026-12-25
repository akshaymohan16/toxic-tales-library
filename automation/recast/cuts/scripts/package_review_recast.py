"""Build review packages using the active edition without changing review rules."""
import build_recast
import package_review

if __name__ == '__main__':
    package_review.current = build_recast
    package_review.main()
