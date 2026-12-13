@props(['icon', 'level' => 'h2'])

<{{ $level }} {{ $attributes->class('flet-heading') }}><span class="flet-tile"><x-flet-icon :name="$icon" /></span>{{ $slot }}</{{ $level }}>
