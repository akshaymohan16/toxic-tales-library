"""Use the configured cinema dispatcher with the unchanged review packager."""
import build_cinema
import package_review

if __name__ == '__main__':
    package_review.current = build_cinema
    package_review.main()
