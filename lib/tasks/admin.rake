namespace :admin do
  desc 'Make an existing user an admin: rails "admin:grant[user@example.com]"'
  task :grant, [:email] => :environment do |_task, args|
    user = User.find_by(email: args[:email].to_s.downcase.strip)
    abort "No user found with email #{args[:email].inspect}" unless user

    user.update!(role: User::ADMIN, active: true, approved_at: user.approved_at || Time.current)
    puts "#{user.email} is now an admin."
  end
end
