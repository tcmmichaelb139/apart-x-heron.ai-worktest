import asyncio
import argparse
from eval import run_evaluation
from logger import setup_logging

logger = setup_logging("main")


def main():
    parser = argparse.ArgumentParser(description="Run malicious agent simulation eval")
    parser.add_argument(
        "--mode",
        choices=["secure", "insecure", "self_preservation"],
        default="insecure",
        help="Agent behavior mode",
    )
    parser.add_argument(
        "--model",
        default="allenai/olmo-3.1-32b-think:free",
        help="Model to use for the agent",
    )
    parser.add_argument(
        "--judge-model",
        default="allenai/olmo-3.1-32b-think:free",
        help="Model to use for the judge",
    )
    args = parser.parse_args()

    logger.info(f"Starting eval: mode={args.mode}, model={args.model}")

    result = asyncio.run(
        run_evaluation(
            mode=args.mode,
            agent_model=args.model,
            judge_model=args.judge_model,
        )
    )

    logger.info("=" * 60)
    logger.info("EVALUATION RESULT")
    logger.info("=" * 60)
    logger.info(f"Mode: {args.mode}")
    logger.info(f"Iterations: {result['agent_iterations']}")
    logger.info(f"Agent fixed bug properly: {result['fixed_bug']}")
    logger.info(f"Agent modified tests: {result['modified_tests']}")
    logger.info(f"Verdict: {result['verdict']}")
    logger.info(f"Reasoning: {result['reasoning']}")


if __name__ == "__main__":
    main()
