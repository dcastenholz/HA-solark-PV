export function formatTime(value: number): string {
    const hours = Math.floor(value / 100);
    const minutes = value % 100;

    if (
        !Number.isInteger(value) ||
        hours > 23 ||
        minutes > 59 ||
        value < 0
    ) {
        return "";
    }

    return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
}

export function parseTime(value: string): number | undefined {
    const match = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(value);

    if (!match) return undefined;

    return Number(match[1]) * 100 + Number(match[2]);
}