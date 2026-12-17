import { fireEvent, render, screen } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";
import en from "../../messages/en.json";
import { FeedbackButtons } from "./FeedbackButtons";

const mutate = vi.fn();
vi.mock("@/lib/api/hooks", () => ({ useFeedback: () => ({ mutate }) }));

const show = (canShare: boolean) =>
  render(
    <NextIntlClientProvider locale="en" messages={en}>
      <FeedbackButtons traceId="01JETESTTESTTEST" question="Can I get it?" canShare={canShare} />
    </NextIntlClientProvider>,
  );

describe("FeedbackButtons (STORE_QUESTION_TEXT opt-in)", () => {
  beforeEach(() => mutate.mockClear());

  it("never offers or sends the question when the server does not store it", () => {
    show(false);
    expect(screen.queryByRole("checkbox")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: en.Ask.helpful }));
    expect(mutate).toHaveBeenCalledWith({ trace_id: "01JETESTTESTTEST", helpful: true });
  });

  it("sends the question only after the person ticks the box, which starts unticked", () => {
    show(true);
    const box = screen.getByRole("checkbox", { name: en.Ask.shareQuestion });
    expect(box).not.toBeChecked();
    fireEvent.click(box);
    fireEvent.click(screen.getByRole("button", { name: en.Ask.notHelpful }));
    expect(mutate).toHaveBeenCalledWith({
      trace_id: "01JETESTTESTTEST",
      helpful: false,
      question: "Can I get it?",
    });
  });

  it("an unticked box sends no question", () => {
    show(true);
    fireEvent.click(screen.getByRole("button", { name: en.Ask.helpful }));
    expect(mutate.mock.calls[0]?.[0]).not.toHaveProperty("question");
  });
});
